"""Three additional prespecified queries per benchmark case. Run from backend."""
from compare_retrieval import OUT, audit
import csv
import json
from statistics import mean
from app.rag.legislation import references
from app.rag.temporal import eligible

# Deliberately misleading inputs only. These are not legal recommendations.
DISTRACTORS = [
    "CrPC 155", "IPC 354", "Indian Evidence Act 62", "IPC 304", "CrPC 439",
    "CrPC 155", "CrPC 50", "IPC 403", "IPC 403", "IPC 403",
    "IPC 304", "Indian Evidence Act 102", "Indian Evidence Act 24",
    "Constitution Article 21", "Constitution Article 21", "Constitution Article 25",
    "Constitution Article 21", "Constitution Article 21", "CrPC 170", "CrPC 437",
]


def main():
    frozen = json.loads((OUT / "retrieval-audit.json").read_bytes())
    assert frozen == json.loads(audit.REPORT.read_bytes())
    seed = audit.load_sections()
    db = audit.get_vectorstore().get(include=["documents", "metadatas"])
    assert audit.check_index(seed, db) == frozen["index_sha256"]
    assert audit.settings.EMBEDDING_PROVIDER == "chroma_default"
    plan = []
    for i, ((case, _, source), row, wrong) in enumerate(zip(
            audit.validate(), frozen["cases"], DISTRACTORS, strict=True), 1):
        assert case.case_id == row["case_id"] == f"LA-{i:03d}"
        trial = case.to_case()
        laws = trial.applicable_laws
        partial = laws[:len(laws)//2] if len(laws)>1 else ["CrPC"]
        if len(laws)==1:
            assert laws == ["CrPC 154"]
        corpus = {r["metadata"]["document_id"]:r for r in seed
                  if eligible(r["metadata"], source.decision_date)}
        key, _ = audit.provision(wrong, corpus)
        assert key in corpus and key not in row["available_ids"] and references(wrong)[1], wrong
        for mode, hints in [("dense_full", laws), ("hybrid_partial", partial), ("hybrid_wrong", [wrong])]:
            plan.append(dict(case=case.case_id, split=row["split"], method=mode, hints=hints,
                             as_of=source.decision_date.isoformat(), expected=row["available_ids"],
                             distractor=key if mode=="hybrid_wrong" else ""))
    assert len(plan)==60
    planfile = OUT / "robustness-plan.json"
    if planfile.exists():
        assert json.loads(planfile.read_bytes()) == plan
    else:
        planfile.write_text(json.dumps(plan, indent=2),encoding="utf8")
    trials = {c.case_id:c.to_case() for c,_,_ in audit.validate()}
    results = []
    for entry in plan:
        from datetime import date
        trial = trials[entry["case"]]
        query = trial.legal_question + "\n" + trial.facts
        hints = entry["hints"]
        dense = entry["method"] == "dense_full"
        if dense:
            query += "\n" + "; ".join(hints)
        docs = audit.retrieve(query, top_k=5, hybrid=not dense, as_of=date.fromisoformat(entry["as_of"]),
                              applicable_laws=[] if dense else hints)
        ids = [d.metadata["document_id"] for d in docs]
        assert len(ids)==len(set(ids))<=5
        expected = set(entry["expected"])
        hits = len(expected.intersection(ids))
        results.append(dict(case=entry["case"],split=entry["split"],method=entry["method"],
                            matched=hits,expected=len(expected),recall=hits/len(expected),
                            precision=hits/5,retrieved="|".join(ids),missing="|".join(sorted(expected-set(ids))),
                            distractor_rank=ids.index(entry["distractor"])+1 if entry["distractor"] in ids else ""))
    with (OUT / "robustness.csv").open("w",encoding="utf8",newline="") as f:
        w=csv.DictWriter(f,fieldnames=results[0],lineterminator="\n")
        w.writeheader()
        w.writerows(results)
    for split,mode in sorted({(r["split"],r["method"]) for r in results}):
        rows=[r for r in results if (r["split"],r["method"])==(split,mode)]
        print(split,mode,sum(r["matched"] for r in rows),mean(r["recall"] for r in rows),
              mean(r["precision"] for r in rows),sum(not r["missing"] for r in rows),
              sum(bool(r["distractor_rank"]) for r in rows))


if __name__=="__main__":
    main()
