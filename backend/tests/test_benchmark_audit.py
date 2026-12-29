import json
from types import SimpleNamespace

import pytest

import audit_benchmark as audit


def test_clause_and_edition_gaps():
    corpus = {"in-coi-a19": {"text": "(2) public order"},
              "in-crpc-s41": {"text": "(b) implement of house-breaking"}}
    assert audit.provision("CrPC 41A", corpus)[1] == "absent"
    assert audit.provision("CrPC 41(1)(b)", corpus)[1] == "missing wording"
    assert audit.provision("Constitution Article 19(2) (original)", corpus)[1] == "wrong edition"
    assert audit.provision("Constitution Article 19(2)", corpus)[1] == "present"
    assert audit.provision("Constitution Article 19(6)", corpus)[1] == "missing wording"


def test_index_rejects_text_and_metadata_drift():
    seed = [{"metadata": {"document_id": "example"}, "text": "original"}]
    doc = audit.split_documents(seed)[0]
    data = dict(ids=[doc.metadata["chunk_id"]], documents=["original"], metadatas=[doc.metadata])
    audit.check_index(seed, data)
    for changes in (dict(documents=["edited"]), dict(metadatas=[{}])):
        with pytest.raises(ValueError, match="Index differs"):
            audit.check_index(seed, data | changes)


def test_probe_uses_only_public_inputs_and_detects_duplicate_target(monkeypatch):
    case, ref, source = audit.validate()[0]
    meta = dict(document_id="duplicate", pdf_sha256=source.sha256, year=2024)

    def probe(query, *, top_k, applicable_laws, as_of, clause_context):
        assert clause_context
        assert as_of == source.decision_date
        assert query == case.legal_question + "\n" + case.facts
        assert applicable_laws == case.applicable_laws and top_k == 5
        return [SimpleNamespace(metadata=meta, page_content="excerpt")]

    monkeypatch.setattr(audit, "retrieve", probe)
    row = audit.audit_case(case, ref, source, {"duplicate": {"metadata": meta}})
    assert row["target_hits"] == row["later_year_hits"] == ["duplicate"]
    assert row["gaps"] == {"CrPC 154": "absent"}


def test_snapshot_consistent_with_benchmark():
    report = json.loads(audit.REPORT.read_bytes())
    assert report["manifest_sha256"] == audit.digest((audit.DATA / "manifest.json").read_bytes())
    assert len(report["cases"]) == 20
    for row, (case, ref, _) in zip(report["cases"], audit.validate(), strict=True):
        assert (row["case_id"], row["split"]) == (case.case_id, ref.split)
        assert set(row["mapped"]).isdisjoint(row["gaps"])
        assert set(row["mapped"]) | set(row["gaps"]) == set(ref.relevant_authorities)
        assert set(row["missed_ids"]) == set(row["available_ids"]) - set(row["top5"])
        assert len(row["top5"]) == len(set(row["top5"])) <= 5
    for split, counts in report["summary"].items():
        assert audit.summarize([r for r in report["cases"] if r["split"] == split]) == counts
