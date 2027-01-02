"""Run with backend dependencies. Only aggregate counts and public IDs leave the index."""
import csv
import json
import sys
from pathlib import Path
from statistics import mean

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent / "backend"))
import audit_benchmark as audit


def main():
    archive = json.loads(audit.REPORT.read_bytes())
    audit.REPORT = OUT / "retrieval-audit.json"
    audit.main()
    current = json.loads(audit.REPORT.read_bytes())
    if archive != current:
        raise ValueError("Audit differs from reference. Review index and methodology.")
    rows = []
    for (case, _, source), labels in zip(audit.validate(), current["cases"], strict=True):
        assert case.case_id == labels["case_id"]
        trial = case.to_case()
        expected = set(labels["available_ids"])
        for name in ("dense", "hybrid", "hybrid_with_hints"):
            docs = audit.retrieve(
                trial.legal_question + "\n" + trial.facts, top_k=5,
                hybrid=name != "dense", as_of=source.decision_date,
                applicable_laws=trial.applicable_laws if name == "hybrid_with_hints" else [],
            )
            ids = list(dict.fromkeys(doc.metadata["document_id"] for doc in docs))
            assert len(ids) <= 5 and expected
            if name == "hybrid_with_hints":
                assert ids == labels["top5"]
            hits = len(expected.intersection(ids))
            rows.append(dict(case=case.case_id, split=labels["split"], method=name,
                             matched=hits, expected=len(expected), recall=hits / len(expected),
                             retrieved="|".join(ids), missing="|".join(sorted(expected-set(ids)))))
    with (OUT / "retrieval-comparison.csv").open("w", encoding="utf8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    for split, method in sorted({(r["split"], r["method"]) for r in rows}):
        subset = [r for r in rows if (r["split"], r["method"]) == (split, method)]
        print(split, method, sum(r["matched"] for r in subset), sum(r["expected"] for r in subset),
              mean(r["recall"] for r in subset), sum(not r["missing"] for r in subset))


if __name__ == "__main__":
    main()
