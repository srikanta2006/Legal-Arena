import hashlib
import json
from collections import Counter
from pathlib import Path

import pytest
from pydantic import ValidationError

from app.models.benchmark import BenchmarkInput, JudgmentSource, Reference
from app.models.schemas import CaseCreate

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "data/benchmarks/v1"


def records(name, schema):
    rows = [schema.model_validate_json(line) for line in (DATA / name).read_bytes().splitlines()]
    assert len(rows) == 20
    assert [row.case_id for row in rows] == [f"LA-{i:03}" for i in range(1, 21)]
    return rows


def test_freeze():
    manifest = json.loads((DATA / "manifest.json").read_bytes())
    assert manifest["version"] == "1.0.0" and manifest["cases"] == 20
    assert set(manifest["sha256"]) == {"cases.jsonl", "references.jsonl", "sources.jsonl"}
    for name, digest in manifest["sha256"].items():
        assert hashlib.sha256((DATA / name).read_bytes()).hexdigest() == digest


def test_documented_cases():
    cases = records("cases.jsonl", BenchmarkInput)
    refs = records("references.jsonl", Reference)
    sources = records("sources.jsonl", JudgmentSource)
    assert len({s.sha256 for s in sources}) == len({s.document_id for s in sources}) == 20
    assert len({c.legal_question for c in cases}) == 20
    assert [r.split for r in refs] == ["development"] * 5 + ["holdout"] * 15
    assert Counter(r.category for r in refs) == dict(
        procedure=4, offences=4, evidence=4, constitutional=5, bail=3
    )
    assert Counter(r.difficulty for r in refs) == dict(basic=6, intermediate=8, advanced=6)
    for case, ref, source in zip(cases, refs, sources, strict=True):
        assert ref.target_document_id == source.document_id
        assert max(source.fact_pages + source.holding_pages) <= source.page_count
        path = (ROOT / source.path).resolve()
        assert path.is_relative_to(ROOT / "data")
        pdf = path.read_bytes()
        assert b"%PDF-" in pdf[:16]
        assert hashlib.sha256(pdf).hexdigest() == source.sha256
        trial = case.to_case()
        assert type(trial) is CaseCreate
        assert trial.model_dump() == case.model_dump(exclude={"case_id"})
        for value in (case.case_id, source.case_name, source.citation, ref.actual_outcome):
            assert value not in trial.model_dump_json()


def test_input_refuses_labels():
    case = records("cases.jsonl", BenchmarkInput)[0]
    with pytest.raises(ValidationError, match="extra_forbidden"):
        BenchmarkInput.model_validate(dict(case.model_dump(), answer="yes"))
