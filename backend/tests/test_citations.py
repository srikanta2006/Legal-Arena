import json
from unittest.mock import MagicMock

import pytest
from langchain_core.runnables import RunnableLambda

from app.agents import defence, prosecution, judge
from app.graph.debate_graph import create_debate_graph
from app.models.schemas import AgentOutput, FinalVerdictOutput, JudgeOutput, StrategyMemory
from app.rag.citations import CitationError, check_prose, evidence, judicial_evidence, select
from app.rag.ingest import split_documents
from app.rag.seed import load_sections

pytestmark = pytest.mark.usefixtures("simulated_review")


@pytest.fixture
def docs():
    return split_documents(load_sections())


def test_verified_catalog_and_exact_scope(docs):
    allowed = evidence(docs[:1])
    key = docs[0].metadata["chunk_id"]
    src, = select([key, key], allowed)
    assert src.metadata == docs[0].metadata
    assert src.relevant_text == docs[0].page_content
    for invalid in ("unknown", docs[1].metadata["chunk_id"], src.document_id):
        with pytest.raises(CitationError):
            select([key, invalid], allowed)
    with pytest.raises(CitationError):
        select([key], {})
    with pytest.raises(CitationError):
        judicial_evidence({"defence_sources": [src.model_copy(update={"citation": "changed"})]})


@pytest.mark.parametrize("field", ["citation", "page_content", "source", "chunk_id", "case_name"])
def test_changed_retrieval_rejected(docs, field):
    if field == "page_content":
        docs[0].page_content += " altered"
    else:
        docs[0].metadata[field] = "altered"
    with pytest.raises(CitationError):
        evidence(docs[:1])


@pytest.mark.parametrize("text", [
    "IPC 378", "Section 420", "Example v. Another", "AIR 2099 SC 999",
    "Article 21", "§ 101", "SCC OnLine", "[3]", '"invented quotation"',
    "Cr.P.C. 41", "S. 302", "in-ipc-s378:chunk:0",
])
def test_reject_inline_citations(text):
    with pytest.raises(CitationError):
        check_prose(text)


def run_graph(monkeypatch, docs, attack):
    keys = [d.metadata["chunk_id"] for d in docs[:2]]
    for module, index in [(prosecution, 0), (defence, 1)]:
        monkeypatch.setattr(module, "retrieve", lambda *a, i=index, **kw: [docs[i]])

    def generate(schema, prompt):
        text = prompt.to_messages()[-1].content
        if schema == AgentOutput:
            i = int(keys[1] in text)
            assert keys[1-i] not in text
            return AgentOutput(argument="The facts are disputed.",
                               sources=[keys[0] if attack == "opponent" else keys[i]],
                               memory=StrategyMemory())
        assert all(k in text for k in keys)
        if schema == JudgeOutput:
            score = dict(legal_validity=5, logical_coherence=5, precedent_support=5)
            return JudgeOutput(scores=dict(prosecution=score, defence=score),
                               observations="IPC 999" if attack == "judge" else "Contested.")
        assert schema == FinalVerdictOutput
        return FinalVerdictOutput(round_impacts=[dict(round_number=1, impact="Dispute")],
                                  decisive_round=1, verdict="Undecided", legal_reasoning="Disputed facts.",
                                  strongest_prosecution="Intent", strongest_defence="Consent",
                                  key_authorities=["unknown"] if attack == "verdict" else keys,
                                  decisive_issue="Consent", what_turned_the_case="Uncertainty")

    llm = MagicMock()
    llm.with_structured_output.side_effect = lambda cls: RunnableLambda(lambda p: generate(cls, p))
    for module in (prosecution, defence, judge):
        monkeypatch.setattr(module, "get_llm", lambda: llm)
    return create_debate_graph().invoke(dict(case_facts="Dispute", legal_question="Issue?",
                                             round_number=1, max_rounds=1))


def test_graph_resolves_only_selected_sources(monkeypatch, docs):
    result = run_graph(monkeypatch, docs, None)
    assert result["final_verdict_details"].key_authorities == [d.metadata["citation"] for d in docs[:2]]


@pytest.mark.parametrize("attack", ["opponent", "judge", "verdict"])
def test_graph_rejects_unsupported_citations(monkeypatch, docs, attack):
    with pytest.raises(CitationError):
        run_graph(monkeypatch, docs, attack)
