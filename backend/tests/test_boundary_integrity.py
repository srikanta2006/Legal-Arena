"""Phase 19.3–4. Isolated fixtures never send prompts or call a provider."""
from datetime import date
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.graph.nodes import (DefenceTurn, JudicialTurn, PrivacyError, ProsecutionTurn,
                             VerdictTurn, advocate, project)
from app.models.schemas import AgentOutput, AgentScores, JudgeOutput, StrategyMemory
from app.rag import claims
from app.rag.citations import CitationError, evidence, judicial_evidence
from app.rag.ingest import split_documents
from app.rag.seed import load_sections
from app.rag.temporal import eligible

PUBLIC = dict(case_facts="Reported facts.", legal_question="What follows?", round_number=1,
              max_rounds=3, applicable_laws=["IPC"])


@pytest.fixture(scope="module")
def catalog():
    return evidence(split_documents(load_sections()))


@pytest.mark.parametrize("schema", [ProsecutionTurn, DefenceTurn, JudicialTurn, VerdictTurn])
def test_only_public_fields_reach_each_role(schema):
    dirty = PUBLIC | {side + "_" + field: "hidden sentinel"
                      for side in ("prosecution", "defence")
                      for field in ("memory", "retrieval_query", "private_notes", "draft")}
    dirty.update(reference_answer="hidden sentinel", system_prompt="hidden sentinel",
                 prosecution_argument="opening", defence_argument="reply")
    data = project(schema, dirty)
    assert "hidden sentinel" not in str(data)
    assert ("prosecution_argument" in data) == (schema is not ProsecutionTurn)
    assert ("defence_argument" in data) == (schema is not DefenceTurn)
    if "applicable_laws" in data:
        data["applicable_laws"].append("local edit")
        assert PUBLIC["applicable_laws"] == ["IPC"]


@pytest.mark.parametrize("side", ["prosecution", "defence"])
def test_nested_private_metadata_never_leaves_advocate(side, catalog):
    source = next(iter(catalog.values())).model_copy(deep=True)
    source.metadata["strategy"] = "unpublished draft"
    def agent(state):
        return {side + "_argument": "Public submission.", side + "_sources": [source]}
    with pytest.raises((CitationError, PrivacyError)):
        advocate(side, agent)(PUBLIC)


@pytest.mark.parametrize("side", ["prosecution", "defence"])
def test_private_memory_echo_rejected_after_prior_turn(side):
    def agent(state):
        memory = StrategyMemory(concessions=["entire private concession"])
        return {side + "_argument": "Public first turn" if state["round_number"] == 1
                else "Copy ENTIRE   PRIVATE concession.", side + "_memory": memory}
    turn = advocate(side, agent)
    assert "concession" not in str(turn(PUBLIC))
    with pytest.raises(PrivacyError):
        turn(PUBLIC | {"round_number": 2})


@pytest.mark.parametrize("bad", [-1, 11, True, "9", 2.5])
def test_numeric_judicial_score_contract(bad):
    with pytest.raises(ValidationError):
        AgentScores(legal_validity=bad, logical_coherence=5, precedent_support=0)


def test_drafts_cannot_add_private_fields():
    with pytest.raises(ValidationError):
        AgentOutput(argument="Public", sources=[], memory={}, retrieval_query="hidden")
    with pytest.raises(ValidationError):
        AgentOutput(argument="  ", sources=[], memory={})
    with pytest.raises(ValidationError):
        JudgeOutput(scores={side: dict(legal_validity=1, logical_coherence=1, precedent_support=1)
                            for side in ["prosecution", "defence"]},
                    observations="Public", strategy="hidden")


def test_every_indexed_chunk_retains_its_origin(catalog):
    rows = load_sections()
    assert len({r["metadata"]["document_id"] for r in rows}) == len(rows)
    assert {src.document_id for src in catalog.values()} == {r["metadata"]["document_id"] for r in rows}
    for key, src in catalog.items():
        assert key == f"{src.document_id}:chunk:{src.metadata['chunk_index']}"
        assert src.relevant_text.strip() and src.citation.strip()
        assert src.metadata["source"].startswith("https://")
        assert judicial_evidence({"prosecution_sources": [src]})[key] == src


def test_strict_mode_does_not_trust_unverified_or_future_editions(catalog):
    for src in catalog.values():
        meta = src.metadata
        if meta["document_type"] == "Judgment":
            assert not eligible(meta, date(1900, 1, 1), strict=True)
        elif not meta.get("verified_interval"):
            assert not eligible(meta, date(2020, 1, 1), strict=True)


@pytest.mark.parametrize("status,indices", [("supported", [0]), ("supported", [9999]),
                                             ("supported", []), ("nonlegal", [1])])
def test_invalid_passage_selections_are_rejected(catalog, status, indices):
    model = MagicMock()
    model.with_structured_output.return_value.invoke.return_value = claims.LocalFinding(
        factual_record_consistent=True, status=status, passages=indices)
    with pytest.raises(claims.UnsupportedClaim):
        claims._numbered_review(model, ["A claim."], dict(list(catalog.items())[:1]), PUBLIC)


def test_review_cannot_create_missing_evidence():
    model = MagicMock()
    model.with_structured_output.return_value.invoke.return_value = claims.LocalFactCheck(
        factual_record_consistent=True, contains_legal_claim=True)
    with pytest.raises(claims.UnsupportedClaim):
        claims._numbered_review(model, ["The court must act."], {}, {"facts": "A dispute."})
    model.with_structured_output.return_value.invoke.assert_called_once()


def test_local_review_uses_exact_public_source(catalog):
    model = MagicMock()
    model.with_structured_output.return_value.invoke.side_effect = [
        claims.LocalFinding(factual_record_consistent=True, status="supported", passages=[1]),
        claims.EntailmentCheck(fully_entailed=True, changes_condition=False,
                               reverses_actor_or_effect=False, passage=1)]
    key = "sc-lalita:chunk:0"
    result = claims._numbered_review(model, ["A submitted rule."], {key: catalog[key]}, PUBLIC)
    support, = result.findings[0].support
    assert support.chunk_id == key and support.excerpt in catalog[key].relevant_text


@pytest.mark.parametrize("cutoff", ["2022-01-01", "bad-date"])
def test_date_failure_precedes_generation(catalog, monkeypatch, cutoff):
    review = MagicMock()
    monkeypatch.setattr(claims, "_review", review)
    with pytest.raises(claims.UnsupportedClaim, match=".*"):
        claims.verify_claims(["A proposition."], [catalog["in-2023-46-s38:chunk:0"]],
                             case_record={"as_of": cutoff})
    review.assert_not_called()


def test_condition_checks():
    assert claims.changes_rule("The party who would win if neither acted.",
                               ["The party who would fail if neither acted."])
    assert not claims.changes_rule("The party who would lose if neither acted.",
                                   ["The party who would fail if neither acted."])
    assert claims.changes_rule("A alone cannot qualify unless B also occurs.", ["A or B qualifies."])
    assert not claims.changes_rule("A alone qualifies.", ["A or B qualifies."])


@pytest.mark.parametrize("changed", [True, False])
def test_confirmation_must_preserve_conditions(catalog, changed):
    model = MagicMock()
    model.with_structured_output.return_value.invoke.return_value = claims.EntailmentCheck(
        fully_entailed=True, changes_condition=changed, reverses_actor_or_effect=False, passage=1)
    key = "sc-lalita:chunk:0"
    passage = claims.Support(chunk_id=key, excerpt=catalog[key].relevant_text)
    assert claims._confirm(model, "A rule.", {1: passage}, PUBLIC) == (None if changed else 1)
