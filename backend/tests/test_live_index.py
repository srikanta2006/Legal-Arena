"""Optional read-only probes. Run from backend with LEGALARENA_LIVE_INDEX=1."""
import json
import os

import pytest

from app.config import settings
from app.rag.retriever import retrieve
from app.rag.seed import load_sections
from app.rag.vectorstore import get_vectorstore
from audit_benchmark import REPORT, audit_case, check_index, validate

pytestmark = pytest.mark.skipif(os.environ.get("LEGALARENA_LIVE_INDEX") != "1",
                                reason="Requires the audited local Chroma collection")


def test_audited_local_collection():
    assert settings.EMBEDDING_PROVIDER == "chroma_default"
    seed = load_sections()
    snapshot = json.loads(REPORT.read_bytes())
    index = get_vectorstore().get(include=["documents", "metadatas"])
    assert check_index(seed, index) == snapshot["index_sha256"]
    corpus = {row["metadata"]["document_id"]: row for row in seed}
    for trial, previous in zip(validate(), snapshot["cases"], strict=True):
        current = audit_case(*trial, corpus)
        case_id = current["case_id"]
        assert case_id == previous["case_id"]
        assert current["mapped"] == previous["mapped"], case_id
        assert not current["gaps"] and not current["missed_ids"], case_id
        assert not current["outside_date_bounds"] and not current["missing_after_context"], case_id
        if current["split"] == "holdout":
            assert not current["target_hits"], case_id
            assert current["statute_quote_hits"] == previous["statute_quote_hits"], case_id


def test_exclusion_applies_to_ranked_and_expanded_evidence():
    assert settings.EMBEDDING_PROVIDER == "chroma_default"
    seen = set()
    for case, _, src in validate():
        docs = retrieve(case.legal_question, applicable_laws=case.applicable_laws,
                        as_of=src.decision_date, top_k=5, full_context=True,
                        filters={"pdf_sha256": {"$ne": src.sha256}})
        for doc in docs:
            assert doc.metadata["pdf_sha256"] != src.sha256, case.case_id
            assert doc.metadata["document_id"] != src.document_id, case.case_id
        if docs:
            seen.add(case.case_id)
    assert len(seen) == 20
