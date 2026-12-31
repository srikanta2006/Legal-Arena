"""Exercise the public stream with a historical judgment and deterministic model replies."""
import json
import os
from unittest.mock import MagicMock

from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda

from app.agents import defence, judge, prosecution
from app.main import app
from app.models.schemas import AgentOutput, FinalVerdictOutput, JudgeOutput, Source, StrategyMemory
from app.rag import claims
from app.rag.citations import label
from app.rag.retriever import retrieve
from app.rag.ingest import split_documents
from app.rag.seed import load_sections


def test_lalita_courtroom_replay(monkeypatch):
    facts = "A parent reported an alleged kidnapping. Police initially took no action."
    question = "If information discloses a cognizable offence, may police test its truth before registering an FIR?"
    laws = ["CrPC Section 154"]
    if os.environ.get("LEGALARENA_LIVE_INDEX") == "1":
        docs = retrieve(question, applicable_laws=laws, top_k=3, judgment_context=True)
    else:
        docs = [d for d in split_documents(load_sections()) if d.metadata["code"] == "LALITA"]
        for module in (prosecution, defence):
            monkeypatch.setattr(module, "retrieve", lambda *args, **kwargs: docs)
    passage = next(d for d in docs if d.metadata["code"] == "LALITA"
                   and "no preliminary inquiry" in d.page_content)
    key = passage.metadata["chunk_id"]
    rule = "When information discloses a cognizable offence, registration is mandatory and a preliminary inquiry is barred."
    replies = [
        ("The parent reported a kidnapping.", "The allegation remains untested."),
        ("The initial report prompted no action.", "The report does not establish guilt."),
        ("The issue is the initial response.", "The allegation still needs investigation."),
    ]
    observations = ["The parties distinguish reporting from proof.",
                    "The initial inaction remains undisputed.",
                    "The parties agree that guilt remains open."]

    def generate(schema, prompt):
        text = prompt.to_messages()[-1].content
        if schema is AgentOutput:
            number = int(text.split("Round Number: ")[1].splitlines()[0])
            side = int("Previous Defence Memory:" in text)
            argument = replies[number - 1][side]
            if number == 1 and side == 0:
                assert key in text
                argument = rule
            return AgentOutput(argument=argument, sources=[key] if argument == rule else [],
                               memory=StrategyMemory(unresolved_issues=["private marker"]))
        record = json.loads(text.split("Public record: ")[1].split("\nVerified passages: ")[0])
        assert "private marker" not in text
        if schema is JudgeOutput:
            score = dict(legal_validity=8, logical_coherence=7, precedent_support=9)
            return JudgeOutput(scores=dict(prosecution=score, defence=score),
                               observations=observations[len(record) - 1])
        assert schema is FinalVerdictOutput
        assert [r["round"] for r in record] == [1, 2, 3]
        return FinalVerdictOutput(
            verdict="Register the report", legal_reasoning=rule, strongest_prosecution=rule,
            strongest_defence=replies[0][1], decisive_issue="The initial response",
            what_turned_the_case="The parties distinguished reporting from proof.",
            decisive_round=1, key_authorities=[key],
            round_impacts=[dict(round_number=r["round"], impact=r["evaluation"]["observations"])
                           for r in record],
        )

    def review(statements, allowed, case_record):
        assert case_record["facts"] == facts
        findings = []
        for i, text in enumerate(statements, 1):
            support = []
            if text == rule:
                support = [dict(chunk_id=key, excerpt=allowed[key].relevant_text)]
            findings.append(dict(statement_id=i, status="supported" if support else "nonlegal",
                                 support=support))
        return dict(factual_record_consistent=True, findings=findings)

    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda schema: RunnableLambda(lambda p: generate(schema, p))
    for module in (prosecution, defence, judge):
        monkeypatch.setattr(module, "get_llm", lambda: llm)
    monkeypatch.setattr(claims, "_review", review)
    client = TestClient(app)
    response = client.post("/api/cases", json=dict(title="Lalita Kumari", facts=facts,
                           legal_question=question, jurisdiction="India", applicable_laws=laws))
    assert response.status_code == 200
    client.headers["X-Case-Token"] = response.headers["X-Case-Token"]
    stream = client.get("/api/debate/stream/" + response.json()["case_id"])
    events = [json.loads(line[6:]) for line in stream.text.splitlines() if line.startswith("data: ")]
    turn = ["prosecution_completed", "defence_completed", "judge_completed"]
    assert [e["event"] for e in events] == [
        "case_started", *turn, "round_started", *turn, "round_started", *turn,
        "final_verdict_completed", "debate_completed",
    ]
    assert "private marker" not in stream.text
    source = events[1]["data"]["prosecution_sources"][0]
    assert source["metadata"] == passage.metadata
    verdict = events[-2]["data"]["final_verdict_details"]
    assert verdict["key_authorities"] == [label(Source(**source))]
    assert [r["impact"] for r in verdict["round_impacts"]] == observations
