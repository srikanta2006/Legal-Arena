"""Recompute paired scores without model or network access."""
import csv
import argparse
import json
from pathlib import Path
from collections import defaultdict
from lock import check_files

D = Path(__file__).resolve().parent
P = D.parent
archive = D
parser = argparse.ArgumentParser()
parser.add_argument("--batch211", action="store_true")
parser.add_argument("--search-only", action="store_true")
args = parser.parse_args()
if args.batch211:
    D = P/"batch211"


def ledger(path):
    rows = [json.loads(line) for line in path.read_bytes().splitlines()]
    result = {r["id"]: r for r in rows}
    assert len(rows) == len(result)
    return result


def write(name, rows):
    with (D / name).open("w", newline="", encoding="utf8") as f:
        out = csv.DictWriter(f, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)


extra = json.loads((D/"inputs.json").read_bytes())
check_files(P, extra["hashes"])
plan = json.loads((P/"robustness-plan.json").read_bytes()) + extra["searches"]
prior = {r["case"]+"-"+r["method"]: r["retrieved"].split("|")
         for r in csv.DictReader((P/"robustness.csv").read_text().splitlines())}
prior.update({k:v["retrieved"] for k,v in ledger(archive/"before-search.jsonl").items()})
original = prior.copy()
new = ledger(D/"after-search.jsonl")
assert len(prior) == len(plan) == len(new) == 68
controls = ledger(D/"after-controls.jsonl")
assert len(controls)==20
plan += [dict(s,method="hybrid_with_hints") for s in plan if s["method"]=="dense_full"]
new.update(controls)
prior.update({r["case"]+"-"+r["method"]:r["retrieved"].split("|")
              for r in csv.DictReader((P/"retrieval-comparison.csv").read_text().splitlines())
              if r["method"]=="hybrid_with_hints"})
assert list(new) == [r["case"]+"-"+r["method"] for r in plan]
if args.batch211:
    prior = {k:v["retrieved"] for task in ("search", "controls")
             for k,v in ledger(archive/f"after-{task}.jsonl").items()}
    assert prior.keys() == new.keys()
groups = defaultdict(list)
paired = []
for r in plan:
    key = r["case"]+"-"+r["method"]
    expected = set(r["expected"])
    wrong = r.get("distractor") or (original[key][0] if r["method"]=="incorrect" else "")
    paired.append(dict(id=key,split=r["split"],expected="|".join(sorted(expected)),
                       before="|".join(prior[key]),after="|".join(new[key]["retrieved"]),
                       lost="|".join(sorted(expected.intersection(prior[key])-set(new[key]["retrieved"]))),
                       gained="|".join(sorted(expected.intersection(new[key]["retrieved"])-set(prior[key])))))
    for stage, hits in [("before", prior[key]), ("after", new[key]["retrieved"])]:
        assert len(set(hits)) == len(hits) <= 5 and hits
        n = len(expected.intersection(hits))
        groups[r["split"],r["method"],stage].append(
            (n, n/len(expected), n/5, n==len(expected), hits[0]==wrong, wrong in hits, hits[0] in expected))
summary = []
for (split, method, stage), values in groups.items():
    n = len(values)
    count, recall, precision, full, first, present, good = map(sum,zip(*values))
    summary.append(dict(split=split, method=method, stage=stage, queries=n, hits=count,
                        recall=round(100*recall/n,2), precision=round(100*precision/n,2),
                        complete=full, wrong_first=first, wrong_present=present, expected_first=good))
write("search-summary.csv",summary)
write("paired-search.csv",paired)
if args.search_only:
    raise SystemExit(0)
cases = json.loads((P/"citation-plan.json").read_bytes())["cases"] + extra["claims"]
before = (ledger(archive/"after-claims.jsonl") if args.batch211 else
          ledger(P/"citation-results.jsonl") | ledger(D/"before-claims.jsonl"))
after = ledger(D/"after-claims.jsonl")
assert len(before) == len(after) == len(cases) == 120
assert list(after) == [r["id"] for r in cases]
summary = []
for label, batch in [("original",cases[:100]),("additional",cases[100:])]:
    for stage, results in [("before",before),("after",after)]:
        scores = defaultdict(int)
        errors = []
        for r in batch:
            key = r["id"]
            outcome = results[key]["outcome"]
            assert outcome in ("accept","reject"), (key,outcome)
            yes = outcome=="accept"
            ok = yes==r["expect_accept"]
            scores[("T" if ok else "F")+("P" if yes else "N")] += 1
            if not ok:
                errors.append(key)
        tp, tn, fp, fn = (scores[k] for k in ("TP","TN","FP","FN"))
        summary.append(dict(batch=label,stage=stage,tp=tp,tn=tn,fp=fp,fn=fn,
            accuracy=100*(tp+tn)/len(batch),precision=round(100*tp/(tp+fp),2),
            recall=round(100*tp/(tp+fn),2),f1=round(200*tp/(2*tp+fp+fn),2),errors="|".join(errors)))
write("claims-summary.csv",summary)
write("paired-claims.csv", [dict(id=r["id"], subtype=r["subtype"],expected="accept" if r["expect_accept"] else "reject",
                                 before=before[r["id"]]["outcome"], after=after[r["id"]]["outcome"],
                                 reason=after[r["id"]]["reason"]) for r in cases])
