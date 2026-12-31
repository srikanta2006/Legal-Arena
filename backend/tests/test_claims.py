from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda

from app.agents import prosecution, defence, judge, generic
from app.main import app
from app.models.schemas import (AgentOutput, StrategyMemory, JudgeOutput, PublicRound,
                                FinalVerdictOutput, AnalysisDraft, Case)
from app.rag import claims
from app.rag.citations import evidence
from app.rag.ingest import split_documents
from app.rag.seed import load_sections


@pytest.fixture
def docs():
    return [d for d in split_documents(load_sections())
            if d.metadata["document_id"] in ("in-ipc-s319", "in-ipc-s379")]


def finding(i=1, status="nonlegal", support=None):
    return dict(statement_id=i, status=status, support=support or [])


def respond(monkeypatch, *findings):
    monkeypatch.setattr(claims, "_review", lambda *_: {
        "factual_record_consistent": True, "findings": list(findings)
    })


def test_binds_each_explanation_to_its_actual_passage(monkeypatch, docs):
    allowed = evidence(docs)
    links = [dict(chunk_id=k, excerpt=s.relevant_text) for k, s in allowed.items()]
    respond(monkeypatch, finding(1, "supported", links[:1]), finding(2, "supported", links[1:]))
    result = claims.verify_claims(["Bodily pain counts as hurt. A fine alone is possible for theft."],
                                  list(allowed.values()))
    assert len(result.findings) == 2
    for wrong in [links[1]["excerpt"], "invented wording " * 3, "pain"]:
        respond(monkeypatch, finding(1, "supported", [dict(links[0], excerpt=wrong)]))
        with pytest.raises(claims.UnsupportedClaim):
            claims.verify_claims(["A proposition."], list(allowed.values())[:1])


def test_no_unused_or_unselected_sources(monkeypatch, docs):
    allowed = evidence(docs)
    key = next(iter(allowed))
    respond(monkeypatch, finding(1, "supported", [
        dict(chunk_id=key, excerpt=allowed[key].relevant_text)]))
    for sources in [[], list(allowed.values()), list(allowed.values())[1:]]:
        with pytest.raises(claims.UnsupportedClaim):
            claims.verify_claims(["A proposition."], sources)


@pytest.mark.parametrize("status", ["contradicted", "insufficient", "supported"])
def test_no_evidence_or_missing_support(monkeypatch, status):
    respond(monkeypatch, finding(1), finding(2, status))
    with pytest.raises(claims.UnsupportedClaim):
        claims.verify_claims(["The facts are disputed. Every theft requires imprisonment."], [])


@pytest.mark.parametrize("ids", [[], [1], [1, 1], [2, 1], [1, 2, 3]])
def test_incomplete_reviews_fail_closed(monkeypatch, ids):
    respond(monkeypatch, *(finding(i) for i in ids))
    with pytest.raises(claims.ReviewUnavailable):
        claims.verify_claims(["One.", "Two."], [])


def test_failure_sanitized(monkeypatch):
    monkeypatch.setattr(claims, "get_llm", MagicMock(side_effect=RuntimeError("private detail")))
    with pytest.raises(claims.ReviewUnavailable) as exc:
        claims.verify_claims(["A factual assertion."], [])
    assert "private detail" not in str(exc.value)


def stub_model(monkeypatch, module, draft):
    llm = MagicMock()
    llm.with_structured_output.return_value = RunnableLambda(lambda _: draft)
    monkeypatch.setattr(module, "get_llm", lambda: llm)


@pytest.mark.parametrize("module", [prosecution, defence, generic])
def test_agent_rejects_genuine_but_misused_source(monkeypatch, docs, module):
    doc = docs[-1]
    monkeypatch.setattr(module, "retrieve", lambda *a, **kw: docs)
    ids = [doc.metadata["chunk_id"]]
    claim = "Every theft requires imprisonment."
    seen = []

    def reject(texts, sources, case_record=None):
        if module != generic:
            assert case_record == {"facts": "f", "question": "q"}
        seen.append((texts, list(sources)))
        return {"factual_record_consistent": True, "findings": [finding(1, "contradicted")]}

    monkeypatch.setattr(claims, "_review", reject)
    with pytest.raises(claims.UnsupportedClaim):
        if module == generic:
            stub_model(monkeypatch, module, AnalysisDraft(legal_issues=[], argument=claim,
                       authorities=ids, assumptions=[], weaknesses=[]))
            generic.analyze_case(Case(title="test", case_id="id", created_at="2026-01-01T00:00:00Z",
                                facts="f", legal_question="q", jurisdiction="India", applicable_laws=[]))
        else:
            stub_model(monkeypatch, module, AgentOutput(argument=claim, sources=ids,
                       memory=StrategyMemory(concessions=["private marker"])))
            node = prosecution.prosecution_node if module == prosecution else defence.defence_node
            node(dict(case_facts="f", legal_question="q"))
    assert seen == [([claim], ids)]


def test_judge_and_turning_point_checked(monkeypatch):
    state = dict(case_facts="f", legal_question="q", round_number=1, max_rounds=1,
                 prosecution_argument="p", defence_argument="d")
    score = dict(legal_validity=5, logical_coherence=5, precedent_support=0)
    output = JudgeOutput(scores=dict(prosecution=score, defence=score),
                         observations="Disputed.", questions=["Is punishment mandatory?"])
    stub_model(monkeypatch, judge, output)
    respond(monkeypatch, finding(), finding(2, "insufficient"))
    with pytest.raises(claims.UnsupportedClaim):
        judge.judge_node(state)
    state["debate_history"] = [PublicRound(round_number=1, evaluation=output,
        prosecution_argument="p", defence_argument="d", prosecution_sources=[], defence_sources=[])]
    stub_model(monkeypatch, judge, FinalVerdictOutput(
        verdict="Undecided", strongest_prosecution="Intent", strongest_defence="Consent",
        decisive_issue="Intent", legal_reasoning="Unclear", decisive_round=1,
        what_turned_the_case="Imprisonment is mandatory.",
        round_impacts=[dict(round_number=1, impact="Disputed")]))
    respond(monkeypatch, *(finding(i, "insufficient" if i == 6 else "nonlegal") for i in range(1, 8)))
    with pytest.raises(claims.UnsupportedClaim):
        judge.final_verdict_node(state)


def test_no_rejected_claim_in_stream(monkeypatch, docs):
    monkeypatch.setattr(prosecution, "retrieve", lambda *a, **kw: docs)
    def generate(prompt):
        key = docs[-1].metadata["chunk_id"]
        return AgentOutput(argument="Every theft requires imprisonment.",
                           sources=[key] if key in prompt.to_messages()[-1].content else [],
                           memory=StrategyMemory())

    llm = MagicMock()
    llm.with_structured_output.return_value = RunnableLambda(generate)
    monkeypatch.setattr(prosecution, "get_llm", lambda: llm)
    respond(monkeypatch, finding(1, "contradicted"))
    client = TestClient(app)
    registration = client.post("/api/cases", json=dict(title="test", facts="f", legal_question="q",
                       jurisdiction="India", applicable_laws=[]))
    client.headers["X-Case-Token"] = registration.headers["X-Case-Token"]
    case = registration.json()
    body = client.get("/api/debate/stream/" + case["case_id"]).text
    assert "evidence did not support" in body
    assert "Every theft" not in body and "prosecution_completed" not in body
    assert "debate_completed" not in body


def test_explicit_rule_cannot_pass_as_factual(monkeypatch):
    respond(monkeypatch, finding())
    with pytest.raises(claims.UnsupportedClaim):
        claims.verify_claims(["The law requires imprisonment."], [])
    claims.verify_claims(["The parties dispute the timing."], [])
    with pytest.raises(claims.UnsupportedClaim):
        claims.verify_claims(["Police cannot first test the truth of the report."], [])


def test_inconsistent_factual_premise_blocks_even_supported_rule(monkeypatch, docs):
    source = next(iter(evidence(docs).values()))
    link = dict(chunk_id=source.metadata["chunk_id"], excerpt=source.relevant_text)
    monkeypatch.setattr(claims, "_review", lambda *_: {
        "factual_record_consistent": False,
        "findings": [finding(1, "supported", [link])],
    })
    with pytest.raises(claims.UnsupportedClaim):
        claims.verify_claims(["The report was unclear."], [source],
                             case_record={"question": "Assume the report was clear."})
