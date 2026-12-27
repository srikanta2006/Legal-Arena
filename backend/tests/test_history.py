import json
from unittest.mock import MagicMock

import pytest
from langchain_core.runnables import RunnableLambda

from app.agents import judge
from app.graph import debate_graph
from app.models.schemas import FinalVerdictOutput, JudgeOutput, StrategyMemory
from app.rag.citations import CitationError, evidence
from app.rag.ingest import split_documents
from app.rag.seed import load_sections

pytestmark = pytest.mark.usefixtures("simulated_review")


@pytest.fixture
def trial(monkeypatch):
    docs = split_documents(load_sections())
    doc = next(d for d in docs if d.metadata["document_id"] == "in-ipc-s378")
    key = doc.metadata["chunk_id"]
    source = evidence([doc])[key]
    prompts = []
    submissions = {
        "prosecution": ["No permission was given.", "I concede written permission.", "Possession remains."],
        "defence": ["A permit exists.", "The permit was signed.", "The signature stands."],
    }

    def player(side):
        def play(data):
            n = data["round_number"]
            assert "debate_history" not in data
            assert "judge_scores" not in data
            return {
                side + "_argument": submissions[side][n-1],
                side + "_sources": [source] if n == 1 and side == "prosecution" else [],
                side + "_memory": StrategyMemory(unresolved_issues=["private marker"]),
                "retrieval_query": "private search",
            }
        return play

    for side in submissions:
        monkeypatch.setattr(debate_graph, side + "_node", player(side))

    def generate(schema, prompt):
        text = prompt.to_messages()[-1].content
        record, passages = text.split("Public record: ")[1].split("\nVerified passages: ")
        rows = json.loads(record)
        prompts.append((rows, json.loads(passages)))
        if schema == JudgeOutput:
            n = len(rows)
            score = dict(legal_validity=n, logical_coherence=6, precedent_support=3)
            return JudgeOutput(scores=dict(prosecution=score, defence=score),
                               observations=f"Finding {n}", questions=[f"Question {n}"],
                               clarifications=[f"Clarification {n}"])
        assert schema == FinalVerdictOutput
        shift = next(r for r in rows if "concede" in r["prosecution"]["argument"])
        return FinalVerdictOutput(
            verdict="Not established", legal_reasoning="Consent remained unrebutted.",
            strongest_prosecution=rows[0]["prosecution"]["argument"],
            strongest_defence=rows[-1]["defence"]["argument"],
            key_authorities=rows[0]["prosecution"]["cited_chunks"],
            decisive_issue="Consent", decisive_round=shift["round"],
            what_turned_the_case=shift["prosecution"]["argument"],
            round_impacts=[dict(round_number=r["round"], impact=r["evaluation"]["observations"])
                           for r in rows],
        )

    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda schema: RunnableLambda(lambda p: generate(schema, p))
    monkeypatch.setattr(judge, "get_llm", lambda: llm)
    result = debate_graph.create_debate_graph().invoke(dict(
        case_facts="Disputed taking", legal_question="Was there consent?",
        round_number=1, max_rounds=3, debate_history=["private injected"]))
    return result, prompts, source


def test_complete_public_record(trial):
    state, prompts, source = trial
    assert [len(rows) for rows, _ in prompts] == [1, 2, 3, 3]
    assert [r.round_number for r in state["debate_history"]] == [1, 2, 3]
    assert "private" not in str(prompts) + str(state)
    for rows, passages in prompts:
        assert list(passages) == [source.metadata["chunk_id"]]
        assert rows[0]["prosecution"]["cited_chunks"] == list(passages)
        assert not rows[0]["defence"]["cited_chunks"]
        for r in rows[:-1]:
            n = r["round"]
            review = r["evaluation"]
            assert review["scores"]["prosecution"]["legal_validity"] == n
            assert review["questions"] == [f"Question {n}"]
            assert review["clarifications"] == [f"Clarification {n}"]
    verdict = state["final_verdict_details"]
    assert verdict.decisive_round == 2
    assert verdict.what_turned_the_case == "I concede written permission."
    assert verdict.key_authorities == [source.citation]
    assert verdict.strongest_prosecution == "No permission was given."
    assert verdict.strongest_defence == "The signature stands."
    assert [r.impact for r in verdict.round_impacts] == ["Finding 1", "Finding 2", "Finding 3"]


def test_recheck_past_evidence(trial):
    state, _, _ = trial
    state["debate_history"][0].prosecution_sources[0].relevant_text = "altered"
    with pytest.raises(CitationError):
        judge.final_verdict_node(state)


@pytest.mark.parametrize("order", [[1, 3], [1, 1, 3], [2, 1, 3]])
def test_reject_incomplete_or_reordered_history(trial, order):
    state, _, _ = trial
    state["debate_history"] = [state["debate_history"][i-1] for i in order]
    with pytest.raises(ValueError, match="history"):
        judge.final_verdict_node(state)


@pytest.mark.parametrize("invalid", ["missing", "outside", "blank"])
def test_require_round_coverage(trial, monkeypatch, invalid):
    state, _, _ = trial
    verdict = state["final_verdict_details"].model_copy(deep=True)
    if invalid == "missing":
        verdict.round_impacts.pop(0)
    elif invalid == "outside":
        verdict.decisive_round = 4
    else:
        verdict.what_turned_the_case = " "
    fake = MagicMock()
    fake.with_structured_output.return_value = RunnableLambda(lambda _: verdict)
    monkeypatch.setattr(judge, "get_llm", lambda: fake)
    with pytest.raises(ValueError, match="recorded rounds"):
        judge.final_verdict_node(state)
