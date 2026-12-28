"""Only bounded choices leave the model. Draft review is opt-in and ephemeral."""
from typing import Literal

from fastapi import HTTPException
from langsmith import tracing_context
from pydantic import BaseModel

from app.agents.courtroom import ask
from app.rag.citations import _catalog, evidence, judicial_evidence
from app.rag.legislation import references
from app.services.llm import get_llm


class Selection(BaseModel):
    authority: int
    focus: Literal["fact", "condition", "exception", "reply", "conclusion", "assumption"]


COACH = {
    "fact": "Which words in the record support your point? Separate an allegation from an agreed fact.",
    "condition": "Identify one requirement in the passage. Which fact meets it or leaves it open?",
    "exception": "Check the limits of the rule. Would a different reading of the facts change the result?",
    "reply": "Name the opposing point you disagree with. Explain why the same evidence could support another reading.",
    "conclusion": "What follows from your evidence alone? Narrow your conclusion to that point.",
    "assumption": "Have you treated a disputed detail as certain? Try making that part conditional."
}


def search(query):
    # Literal, unranked library lookup. No case details or model recommendations.
    catalog = _catalog()
    _, pins = references(query)
    words = query.casefold().split()
    hits = []
    for key, doc in sorted(catalog.items()):
        m = doc.metadata
        title = f"{m['case_name']} {m['citation']} {key}".casefold()
        if pins:
            match = (m["code"], str(m.get("section", ""))) in pins
        else:
            match = all(word in title for word in words)
        if match and words:
            hits.append(doc)
        if len(hits) == 30:
            break
    return list(evidence(hits).values())


def assist(s, request):
    action = request.action
    if s.level == "expert" or (action != "research" and s.level != "guided"):
        raise HTTPException(403, "This assistance is unavailable at your level.")
    if s.next_turn != s.side:
        raise HTTPException(409, "Assistance is available on your turn.")
    if (action == "review") != bool(request.draft):
        raise HTTPException(422, "Only a draft review accepts a draft.")
    rules = {i: a.rule for i, a in enumerate(s.authorities, 1)}
    if action == "research" and not rules:
        raise HTTPException(422, "No verified rule matched this case.")
    data = dict(question=s.case.legal_question, rules=rules, request=request.question)
    instructions = ("Pick the most relevant numbered rule for the research topic. "
                    "Return zero if none fit. Never draft arguments. Choose focus condition or exception.")
    if action != "research":
        prior = s.history[-1] if s.history else None
        data.update(facts=s.facts, role=s.side, round=len(s.history)+1,
                    opponent=s.current[0].argument if s.current else prior.defence_argument if prior else "",
                    questions=prior.evaluation.questions if prior else [])
        instructions = ("Pick a numbered relevant rule or zero. Choose one coaching focus for the most important "
                        "gap in this draft or the next advocacy task. Consider missing facts, contested assumptions, "
                        "unanswered objections and the judge's questions. Do not supply the answer.")
        if request.draft:
            data["draft"] = request.draft.model_dump()
    with tracing_context(enabled=False):
        choice = ask(get_llm(), Selection, instructions, data)
    index = choice.authority if choice.authority in rules else None
    if index:
        judicial_evidence({"prosecution_sources": s.authorities[index-1].sources})
    if action == "research":
        message = ("Read the passage for exceptions and limits." if choice.focus == "exception"
                   else "Compare the rule’s conditions with the original passage.")
        if not index:
            message = "No matching rule selected. Try a narrower topic."
    else:
        message = COACH[choice.focus]
    s.usage[action] = s.usage.get(action, 0) + 1
    return dict(message=message, authority=index)
