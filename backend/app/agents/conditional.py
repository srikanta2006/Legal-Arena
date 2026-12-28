"""Public conditional arguments. No hypothetical is an additional case fact."""
import re

from langchain_core.exceptions import OutputParserException
from pydantic import BaseModel, ValidationError

from app.agents.limits import unsupported_inference
from app.agents.local import repeated
from app.rag.citations import CitationError, check_prose
from app.rag.hybrid import tokens


class Reading(BaseModel):
    fact: int
    interpretation: str


class BranchDraft(Reading):
    consequence: str


class Reply(BaseModel):
    choice: int
    interpretation: str
    reason: str


class BranchReview(BaseModel):
    grounded: bool
    follows_rule: bool
    responsive: bool
    invents_event: bool


def supports_condition(side, rule):
    # The State challenges a justification but advances the prosecution case.
    defence = any(key.startswith("in-2023-45-") for key in rule.sources)
    return (side == "defence") == defence


def role(side, rule):
    return ("Explain the strongest reading supporting this condition, preserving its limits."
            if supports_condition(side, rule) else "Explain why the evidence may fail to establish this condition.")


def scoped_effect(side, rule):
    """Constrain competing readings to one issue under the selected authority."""
    from app.agents.elements import checklist
    if any(k.startswith("in-iea-s27:") for k in rule.sources):
        point = {"police confession": "separating the discovery-related information from the broader statement",
                 "custody": "attributing the discovery to information supplied in custody",
                 "discovery": "a causal link between the information and the discovery"}.get(rule.issue)
        if not point:
            return None
    elif rule.issue == "onset" and any(k.startswith("in-2023-45-s40:") for k in rule.sources):
        point = "an initial apprehension of bodily danger"
    else:
        terms = list(checklist([rule], rule.rule))
        if len(terms) != 1:
            return None
        point = terms[0][1]
    direction = "stronger" if supports_condition(side, rule) else "weaker"
    return f"the case for {point} becomes {direction}"


def conditional_argument(model, ask, data, rule, facts, used, duplicate):
    candidates = {i: text for i, text in data["facts"].items() if (rule.issue, i) not in used}
    if not candidates:
        return None
    earlier = data["earlier_applications"]
    opponent = data.get("counterpoint")
    request = dict(side=data["side"], phase=data["phase"], question=data["question"],
                   rule=rule.rule, issue=rule.issue, eligible_facts=candidates,
                   opponent=opponent, challenge=data["challenge"], earlier=earlier,
                   context=data["facts"])
    effect_limit = scoped_effect(data["side"], rule)
    instruction = (
        "Argue one plausible interpretation of existing evidence. " + role(data["side"], rule) +
        " Choose a fact number from eligible_facts. Fill the two clauses of 'If [interpretation], "
        "then [consequence]'. Do not include If or then. Name a specific event from that fact in "
        "the interpretation and explain its significance. In the consequence identify exactly "
        "what becomes stronger or weaker under the rule. Do not decide the case. "
        "Answer the opponent's actual inference or point out a missing link. Advance a new point. "
        "No new events, assumed motives, citations, labels or fact numbers. Under 22 words per clause."
    )
    if effect_limit:
        request["fixed_consequence"] = effect_limit
        instruction = (
            "Complete ONLY the interpretation in 'If [interpretation], then [fixed_consequence]'. "
            "Choose a fact number from eligible_facts. Write one specific reading of that event "
            "explaining WHY it leads to the fixed consequence. Use 10 to 26 words without If or then. "
            "Answer the opponent by distinguishing their inference. Account for timing. No new event, "
            "motive, legal rule, citation or ultimate finding. " + role(data["side"], rule))
        if opponent:
            instruction += (" Identify the gap in the other side's interpretation. Explain why the same event "
                            "or a different event supports your competing reading. Do not repeat their conclusion.")
        if data.get("interrupted"):
            instruction += (" Focus on whether an interruption changed the danger at the moment of force. "
                            + ("Distinguish a temporary pause from an end to the threat."
                               if data["side"] == "defence" else
                               "Explain what opportunity for restraint the interruption might have created."))
    reply = bool(effect_limit and opponent and data["challenge"])
    indices = list(candidates)
    if reply:
        request = dict(challenge=data["challenge"], rule=rule.rule,
                       opponent_fact=opponent["premise"], opponent_claim=opponent.get("application"),
                       choices=dict(enumerate(candidates.values(), 1)), consequence=effect_limit)
        instruction = (
            "Answer the public challenge with a conditional rebuttal. Select a choice number. "
            "Complete 'If [interpretation], then [consequence] because [reason]'. "
            "Interpretation names an event from the chosen fact in 6 to 14 words. "
            "Reason explains in 6 to 16 words why the opponent's fact does not settle this issue. "
            "Use only those two facts. No new events, legal authorities or ultimate findings. "
            "Do not repeat If, then or because. " + role(data["side"], rule))
    for attempt in range(2):
        try:
            if attempt:
                request["revision"] = ("Use a concrete detail from exactly one choice, distinguish the "
                                       "opposing inference and narrow the effect to one condition.")
            reason = ""
            if reply:
                answer = ask(model, Reply, instruction, request)
                if not 1 <= answer.choice <= len(indices):
                    continue
                draft = Reading(fact=indices[answer.choice-1], interpretation=answer.interpretation)
                reason = re.sub(r"^because\s+", "", answer.reason.strip(), flags=re.I).rstrip(". ")
                if not 4 <= len(reason.split()) <= 36 or repeated(reason, [draft.interpretation]):
                    continue
            else:
                draft = ask(model, Reading if effect_limit else BranchDraft, instruction, request)
            if draft.fact not in candidates:
                continue
            premise = re.sub(r"^if\s+", "", draft.interpretation.strip(), flags=re.I).rstrip("., ")
            effect = effect_limit or re.sub(r"^then\s+", "", draft.consequence.strip(), flags=re.I).rstrip(". ")
            if effect.startswith("The "):
                effect = "the " + effect[4:]
            if reason:
                effect += " because " + reason
            if premise.startswith("The "):
                premise = "the " + premise[4:]
            if any(not 3 <= len(part.split()) <= 55 or not re.fullmatch(r"[^.?!\n;]+", part)
                   for part in (premise, effect)):
                continue
            text = f"If {premise}, then {effect}."
            check_prose(text)
            shared = set(tokens(premise)) & set(tokens(candidates[draft.fact]))
            # Compare interpretations without the shared wording of the legal test.
            readings = [s[3:].split(", then ", 1)[0] if s.startswith("If ") else s for s in earlier]
            if (not any(len(word) >= 4 for word in shared)
                    or unsupported_inference(text, facts) or duplicate(premise, readings, retry=bool(attempt))
                    or repeated(effect, [premise, rule.rule])
                    or re.search(r"\b(?:guilty|innocent|convict|acquit|verdict|justified|unjustified)\b", text, re.I)):
                continue
            review = ask(model, BranchReview,
                "Review a hypothetical argument, never assume it is a finding. Grounded means the "
                "interpretation plausibly reads the selected fact in context, not that it is certain. "
                "Reject new events or motives, changes to the chronology, absolute verdicts, omitted "
                "exceptions or treating a single condition as sufficient. The consequence must follow "
                "under only this rule and in the direction specified by counsel's role. Responsive requires "
                "addressing the opponent or the opening issue.",
                dict(record=facts, selected_fact=candidates[draft.fact], rule=rule.rule,
                     role=role(data["side"], rule), opponent=opponent, challenge=data["challenge"],
                     issue=data["question"], argument=text))
            if review.grounded and review.follows_rule and review.responsive and not review.invents_event:
                return draft.fact, premise, effect
        except (ValidationError, OutputParserException, CitationError):
            continue
    return None
