"""Real graph, adapters, prompts and SSE with deterministic model and retrieval doubles."""
import asyncio
import json
from collections import Counter
from unittest.mock import MagicMock

import pytest
from fastapi.testclient import TestClient
from langchain_core.runnables import RunnableLambda

from app.agents import defence, judge, prosecution
from app.graph import debate_graph
from app.graph.nodes import PrivacyError, advocate, protect_argument
from app.main import app
from app.models.schemas import AgentOutput, FinalVerdictOutput, JudgeOutput, StrategyMemory
from app.rag.ingest import split_documents
from app.rag.seed import load_sections

pytestmark = pytest.mark.usefixtures("simulated_review")


def initial(name):
    return dict(case_facts=name, legal_question="Public question", round_number=1, max_rounds=3,
                applicable_laws=["BNS"])


@pytest.fixture
def doubles(monkeypatch):
    calls = Counter()
    docs = split_documents(load_sections())[:2]
    ids = [d.metadata["chunk_id"] for d in docs]
    queries = []

    def search(i, query, **kwargs):
        assert "secret" not in query and "public plea" not in query
        queries.append(query)
        return [docs[i]]

    def generate(schema, prompt):
        text = prompt.to_messages()[-1].content
        name = text.split("Case Facts: ")[1].splitlines()[0]
        assert all(query not in text for query in queries)
        if schema == AgentOutput:
            i = int(ids[1] in text)
            assert ids[i] in text and ids[1-i] not in text
            n = int(text.split("Round Number: ")[1].splitlines()[0])
            calls[name, i, n] += 1
            assert "secret" not in text if n == 1 else text.count("secret") == 1
            if n > 1:
                assert f"secret-{name}-{i}-{n-1}" in text
                assert f"clarify-{n-1}" in text
            if i or n > 1:
                assert f"public plea {1-i} round {n if i else n-1}" in text
            return AgentOutput(
                argument=f"public plea {i} round {n}", sources=[],
                memory=StrategyMemory(unresolved_issues=[f"secret-{name}-{i}-{n}"]))
        assert "secret" not in text and all(key not in text for key in ids)
        assert "public plea 0" in text and "public plea 1" in text
        calls[name, schema.__name__] += 1
        if schema == JudgeOutput:
            n = calls[name, schema.__name__]
            score = dict(legal_validity=4, logical_coherence=6, precedent_support=0)
            return JudgeOutput(scores=dict(prosecution=score, defence=score),
                               observations="Public finding", questions=[f"clarify-{n}"])
        assert schema == FinalVerdictOutput
        return FinalVerdictOutput(round_impacts=[dict(round_number=n, impact="Disputed") for n in range(1, 4)],
                                  decisive_round=1, verdict="Undecided", legal_reasoning="Disputed facts.",
                                  strongest_prosecution="Intent", strongest_defence="Consent",
                                  key_authorities=[], decisive_issue="Consent",
                                  what_turned_the_case="Uncertainty")

    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda cls: RunnableLambda(lambda p: generate(cls, p))
    for i, module in enumerate((prosecution, defence)):
        monkeypatch.setattr(module, "retrieve", lambda q, i=i, **kw: search(i, q, **kw))
    for module in (prosecution, defence, judge):
        monkeypatch.setattr(module, "get_llm", lambda: llm)
    return calls, queries, ids


def test_three_round_concurrent_events(doubles):
    calls, queries, ids = doubles
    graph = debate_graph.create_debate_graph()

    async def collect(name):
        return [e async for e in graph.astream_events(dict(initial(name), defence_memory="injected"), version="v2")]

    async def both():
        return await asyncio.gather(collect("alpha"), collect("beta"))

    events = asyncio.run(both())
    for name, run in zip(("alpha", "beta"), events):
        assert calls[name, "JudgeOutput"] == 3 and calls[name, "FinalVerdictOutput"] == 1
        assert all(calls[name, side, n] == 1 for side in (0, 1) for n in (1, 2, 3))
        assert all(value not in str(run) for value in ["injected", "secret", "_memory", *queries, *ids])
    assert len(queries) == 12


def test_public_stream_three_rounds(doubles):
    _, queries, ids = doubles
    client = TestClient(app)
    registration = client.post("/api/cases", json=dict(title="test", facts="gamma", jurisdiction="India",
                       legal_question="Public question", applicable_laws=["BNS"]))
    client.headers["X-Case-Token"] = registration.headers["X-Case-Token"]
    case = registration.json()
    body = client.get("/api/debate/stream/" + case["case_id"]).text
    assert body.count("prosecution_completed") == body.count("defence_completed") == 3
    assert "debate_completed" in body and "final_verdict_completed" in body
    events = [json.loads(line[6:]) for line in body.splitlines() if line.startswith("data: ")]
    verdict = next(e["data"]["final_verdict_details"] for e in events if e["event"] == "final_verdict_completed")
    assert [r["round_number"] for r in verdict["round_impacts"]] == [1, 2, 3]
    assert verdict["decisive_round"] == 1
    assert "debate_history" not in body
    assert all(value not in body for value in ["injected", "secret", "_memory", *queries, *ids])


def test_injected_fields_and_private_outputs(monkeypatch):
    seen = []

    def agent(side):
        def run(data):
            seen.append(data)
            assert "injected" not in str(data)
            assert not any(k.endswith("_sources") for k in data)
            data["applicable_laws"].append("local mutation")
            return {side+"_argument": "public", side+"_memory": StrategyMemory(),
                    "retrieval_query": "private", "reasoning": "private",
                    "judge_questions": ["injected"]}
        return run

    def court(data):
        assert "applicable_laws" not in data and "_memory" not in str(data)
        assert "injected" not in str(data)
        return {"judge_observations": "public", "final_verdict_details": "public"}

    monkeypatch.setattr(debate_graph, "prosecution_node", agent("prosecution"))
    monkeypatch.setattr(debate_graph, "defence_node", agent("defence"))
    monkeypatch.setattr(debate_graph, "judge_node", court)
    monkeypatch.setattr(debate_graph, "final_verdict_node", court)
    result = debate_graph.create_debate_graph().invoke(dict(
        initial("delta"), prosecution_memory="injected", defence_memory="injected",
        defence_argument="injected", judge_questions=["injected"]))
    assert len(seen) == 6 and all(d["applicable_laws"] == ["BNS", "local mutation"] for d in seen)
    assert result["applicable_laws"] == ["BNS"]
    assert all(k not in str(result) for k in ["private", "injected", "_memory"])


def test_private_echo_and_provider_failure():
    note = StrategyMemory(concessions=["private sentinel"])
    with pytest.raises(PrivacyError):
        protect_argument("Here is PRIVATE   SENTINEL", note)
    with pytest.raises(PrivacyError):
        protect_argument("Here is the raw search", query="the raw search")

    def broken(data):
        raise RuntimeError("private sentinel")

    with pytest.raises(PrivacyError) as caught:
        advocate("defence", broken)(initial("case"))
    assert "private sentinel" not in str(caught.value)
    assert caught.value.__context__ is None


def test_same_graph_reused_after_failure(monkeypatch, doubles):
    graph = debate_graph.create_debate_graph()
    original = debate_graph.defence_node

    def fail_second_round(data):
        if data["round_number"] == 2:
            raise RuntimeError(str(data["defence_memory"]))
        return original(data)

    monkeypatch.setattr(debate_graph, "defence_node", fail_second_round)
    with pytest.raises(PrivacyError) as rejected:
        graph.invoke(initial("first"))
    assert "secret" not in str(rejected.value)
    monkeypatch.setattr(debate_graph, "defence_node", original)
    for name in ("second", "third"):
        result = graph.invoke(initial(name))
        assert result["round_number"] == 3
        assert "secret" not in str(result)
