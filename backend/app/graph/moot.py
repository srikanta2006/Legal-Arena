"""One committed LangGraph node per move. Pausing never retains a private model state."""
import re

from langgraph.graph import END, StateGraph
from langsmith import tracing_context

from app.agents.courtroom import CHALLENGES, audit, candidate_rules, public_fact
from app.agents.defence import defence_node
from app.agents.judge import judge_node, final_verdict_node
from app.agents.local import case_sentences, turn_id
from app.agents.progression import fact_roles
from app.agents.prosecution import prosecution_node
from app.graph.nodes import advocate, judicial, protect_argument
from app.graph.state import DebateState
from app.models.issues import Submission
from app.models.moot import Argument, Authority, Session, Speech
from app.rag.citations import check_prose, evidence, judicial_evidence
from app.rag.claims import verify_claims
from app.rag.hybrid import tokens
from app.rag.principles import expanded_laws
from app.rag.retriever import retrieve
from app.services.llm import get_llm


class InvalidArgument(ValueError):
    pass


def start(case, side):
    data = dict(case_facts=case.facts, legal_question=case.legal_question, applicable_laws=case.applicable_laws)
    docs = retrieve(f"{case.legal_question} {case.facts}", top_k=8, applicable_laws=expanded_laws(data),
                    judgment_context=True, full_context=True)
    allowed = evidence(docs)
    options = [Authority(issue=p.issue, rule=p.rule, sources=[allowed[k] for k in p.sources])
               for p in candidate_rules(data, allowed)]
    return Session(case=case, side=side, facts=case_sentences(data), authorities=options)


def public_state(session):
    case = session.case
    history = session.history
    state = dict(case_facts=case.facts, legal_question=case.legal_question,
                 applicable_laws=case.applicable_laws, round_number=min(3, len(history)+1),
                 max_rounds=3, debate_history=history)
    if history:
        last = history[-1]
        state.update(judge_questions=last.evaluation.questions, judge_observations=last.evaluation.observations,
                     required_clarifications=last.evaluation.clarifications, judge_scores=last.evaluation.scores)
        for side in ("prosecution", "defence"):
            for suffix in ("_argument", "_sources"):
                state[side+suffix] = getattr(last, side+suffix)
            state[side+"_irac"] = last.issue_record.submissions.get(side) if last.issue_record else None
    for speech in session.current:
        state[speech.side+"_argument"] = speech.argument
        state[speech.side+"_sources"] = speech.sources
        state[speech.side+"_irac"] = speech.irac
    return state


def human_turn(session: Session, draft: Argument, state):
    side = session.side
    other = "defence" if side == "prosecution" else "prosecution"
    n = state["round_number"]
    if draft.premise > len(session.facts) or (draft.authority or 0) > len(session.authorities):
        raise InvalidArgument("Select a fact and an authority from this case.")
    fact = session.facts[draft.premise-1]
    target = state.get(other+"_argument", "")
    opposing = state.get(other+"_irac")
    text, conclusion = draft.application, draft.conclusion
    for value in (text, conclusion):
        check_prose(value)
        protect_argument(value)
        if not re.fullmatch(r"[^?!\n\r.]+\.?", value):
            raise InvalidArgument("Use one sentence per field. Select citations separately.")
    if not set(tokens(text)).intersection(tokens(fact)):
        raise InvalidArgument("Refer to a concrete detail from your selected fact.")
    conditional = re.match(r"^if (.+?), then .+", text, re.I)
    item = None
    sources = []
    if draft.authority:
        choice = session.authorities[draft.authority-1]
        sources = choice.sources
        judicial_evidence({side+"_sources": sources})
        issue = dict(question=state["legal_question"], selected_fact=fact, counterpoint=target,
                     answer_this=state.get("judge_questions", []))
        claim = text.rstrip(".") + ", therefore " + conclusion
        if len(claim.split()) > 55:
            raise InvalidArgument("Keep your application and conclusion within 54 words combined.")
        if not audit(get_llm(), claim, session.facts, issue, [choice.rule]):
            raise InvalidArgument("The evidence check failed. Connect your fact to the selected rule, address the opposing point and narrow your conclusion.")
        fixed, contested = fact_roles(session.facts)
        item = Submission(turn=turn_id(side, n), issue=choice.issue, rule=choice.rule,
                          authorities=tuple(s.metadata["chunk_id"] for s in sources),
                          premise=draft.premise, premise_status="disputed" if draft.premise in contested else
                          "stipulated" if draft.premise in fixed else "recorded", application=text,
                          conclusion=conclusion, hypothesis=conditional[1] if conditional else None,
                          responds_to=opposing.turn if opposing else None,
                          opposing_premise=opposing.premise if opposing else None,
                          response=draft.response if opposing else "opening")
        point = f"Issue — {item.issue}\nRule — {item.rule}"
    else:
        verify_claims([text, conclusion], [], case_record={"facts": state["case_facts"],
                      "question": state["legal_question"]})
        point = "Factual submission without a cited authority."
    parts = [point]
    challenge = target.split("\n\n")[-1]
    if challenge.startswith("Challenge "):
        parts.append(f"Answer to {turn_id(other, n - int(side == 'prosecution'))} — "
                     + challenge.splitlines()[-1].split(", ", 1)[-1])
    basis = f"{turn_id(side, n)} relies on fact {draft.premise}. My factual basis — {public_fact(fact, session.facts)}"
    if opposing:
        basis += f"\nCounterpoint — {opposing.turn}, fact {opposing.premise} ({draft.response})."
    argument = "\n\n".join(parts) + ("\n" if len(parts) > 1 else "\n\n") + basis
    argument += f"\nApplication — {text}\nConclusion — {conclusion}"
    if target and not (side == "defence" and n == 3):
        question = CHALLENGES[draft.challenge]
        argument += f"\n\nChallenge {turn_id(side, n)} — {draft.challenge}\n{other.title()}, {question[0].lower()+question[1:]}"
    check_prose(argument)
    protect_argument(argument)
    return {side+"_argument": argument, side+"_sources": sources, side+"_irac": item}


def advance(session: Session, draft: Argument | None):
    turn = session.next_turn
    if turn == "complete" or (turn == session.side) != (draft is not None):
        raise InvalidArgument("Wait for your turn or refresh the session.")
    state = public_state(session)
    if draft:
        def run(data):
            return human_turn(session, draft, data)
    elif turn == "judge":
        run = judicial(judge_node)
    elif turn == "verdict":
        run = judicial(final_verdict_node, final=True)
    else:
        run = advocate(turn, prosecution_node if turn == "prosecution" else defence_node)
    graph = StateGraph(DebateState)
    graph.add_node("move", run)
    graph.set_entry_point("move")
    graph.add_edge("move", END)
    with tracing_context(enabled=False):
        result = graph.compile().invoke(state)
    if turn == "judge":
        session.history = result["debate_history"]
        session.current = []
    elif turn == "verdict":
        session.verdict = result["final_verdict_details"]
    else:
        session.current.append(Speech(side=turn, argument=result[turn+"_argument"],
                                      sources=result[turn+"_sources"], irac=result.get(turn+"_irac")))
