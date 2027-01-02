"""Recalculate results from the saved rows without inference or network access."""
import csv
import hashlib
import json
import random
from collections import Counter
from pathlib import Path
from statistics import mean, quantiles

ROOT = Path(__file__).resolve().parent


def read(name):
    return (ROOT / name).read_text(encoding="utf8")


def save(name, rows):
    with (ROOT/name).open("w",encoding="utf8",newline="") as stream:
        out=csv.DictWriter(stream,fieldnames=rows[0],lineterminator="\n")
        out.writeheader()
        out.writerows(rows)


def retrieval():
    audit={r["case_id"]:set(r["available_ids"]) for r in json.loads(read("retrieval-audit.json"))["cases"]}
    rows={}
    for name in ["retrieval-comparison.csv","robustness.csv"]:
        for row in csv.DictReader(read(name).splitlines()):
            case=row["case"]
            ids=row["retrieved"].split("|")
            hits=audit[case].intersection(ids)
            assert len(set(ids))==len(ids)<=5
            assert int(row["matched"])==len(hits) and int(row["expected"])==len(audit[case])
            assert float(row["recall"])==len(hits)/len(audit[case])
            key=(row["split"],row["method"],case)
            assert key not in rows
            rows[key]=hits
    assert len(rows)==120
    stats=[]
    detail=[]
    rng=random.Random(2301)
    for split in ["development","holdout"]:
        cases=sorted(c for s,m,c in rows if s==split and m=="hybrid")
        for method in ["dense","dense_full","hybrid","hybrid_partial","hybrid_wrong","hybrid_with_hints"]:
            matched=[]
            diff=[]
            recall=[]
            for c in cases:
                prev=rows[split,"hybrid",c]
                new=rows[split,method,c]
                matched.append(len(new))
                recall.append(len(new)/len(audit[c]))
                diff.append((len(new)-len(prev))/len(audit[c]))
                detail.append(dict(split=split,method=method,case=c,
                                   lost_vs_hybrid="|".join(sorted(prev-new)),
                                   gained_vs_hybrid="|".join(sorted(new-prev))))
            resamples=[mean(rng.choices(diff,k=len(cases))) for _ in range(10000)]
            cuts=quantiles(resamples,n=40,method="inclusive")
            stats.append(dict(split=split,method=method,cases=len(cases),hits=sum(matched),
                              expected=sum(len(audit[c]) for c in cases),precision5=mean(matched)/5,
                              recall5=mean(recall),complete=recall.count(1),delta_vs_hybrid=mean(diff),
                              paired_lower=cuts[0],paired_upper=cuts[-1]))
    save("retrieval-summary.csv",stats)
    save("retrieval-changes.csv",detail)


def citations():
    manifest=json.loads(read("citation-plan.json"))
    assert hashlib.sha256((ROOT/"citation_experiment.py").read_bytes()).hexdigest()==manifest["script"]
    cases=manifest["cases"]
    results=[json.loads(line) for line in read("citation-results.jsonl").splitlines()]
    assert len(cases)==len(results)==len({r["id"] for r in cases})==100
    assert list(Counter(r["category"] for r in cases).values())==[20]*5
    assert [r["id"] for r in cases]==[r["id"] for r in results]
    merged=[dict(**p,**{k:v for k,v in r.items() if k!="id"}) for p,r in zip(cases,results)]
    def ratio(n,d):
        return n/d if d else None
    scores=[]
    for name,filter_rows,field in [
        ("standalone",merged,"outcome"),
        ("date_screen_scenario",merged,"with_date_filter"),
        ("cited_semantics",[r for r in merged if r["subtype"] in ("supported","irrelevant","contradiction")],"outcome")]:
        counts=Counter((r["expect_accept"],r[field]) for r in filter_rows)
        tp,fp,tn,fn=[counts[k] for k in [(True,"accept"),(False,"accept"),(False,"reject"),(True,"reject")]]
        unavailable=sum(r[field]=="unavailable" for r in filter_rows)
        assert tp+fp+tn+fn+unavailable==len(filter_rows)
        scores.append(dict(condition=name,n=len(filter_rows),unavailable=unavailable,TP=tp,FP=fp,TN=tn,FN=fn,
                           precision=ratio(tp,tp+fp),recall=ratio(tp,tp+fn),F1=ratio(2*tp,2*tp+fp+fn),
                           false_acceptance=ratio(fp,fp+tn),false_rejection=ratio(fn,fn+tp)))
    save("citation-summary.csv",scores)
    save("citation-decisions.csv",[{k:r[k] for k in ["id","subtype","supplied","as_of","expect_accept","outcome","reason","with_date_filter"]} for r in merged])
    print(Counter((r["subtype"],r["outcome"]) for r in merged))


if __name__=="__main__":
    retrieval()
    citations()
