"""Run from backend. Read immutable batch 1/2 inputs, never reuse their decisions."""
from pathlib import Path
import csv, json, sys, hashlib, argparse
from datetime import date
from lock import check_files

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
sys.path.insert(0,str(ROOT))
import citation_experiment as ce
import audit_benchmark as audit

# New paired exercises. Third string is a deliberately false test mutation.
EXTRA=[
 ("ipc-s391","IPC 391","IPC 390","Can an attempted joint robbery by five people constitute dacoity?",
  "Five people who jointly attempt a robbery commit dacoity.",
  "A joint attempt at robbery by five people can never constitute dacoity."),
 ("ipc-s503","IPC 503","IPC 499","Can a threat of injury to reputation intended to cause alarm amount to criminal intimidation?",
  "Threatening to injure another person's reputation with intent to cause that person alarm constitutes criminal intimidation.",
  "Criminal intimidation requires a threat of physical harm and cannot involve reputation alone."),
 ("iea-s26","Indian Evidence Act 26","Indian Evidence Act 24","What limits proof of a confession made in police custody outside the immediate presence of a magistrate?",
  "A confession made in police custody cannot be proved against its maker unless made in the immediate presence of a magistrate.",
  "A confession made in police custody can always be proved against the maker even without a magistrate present."),
 ("iea-s45","Indian Evidence Act 45","Indian Evidence Act 65B","Is expert opinion relevant to a court deciding the identity of handwriting?",
  "When a court must determine handwriting identity the opinion of a person specially skilled in that question is relevant.",
  "A specialist opinion on handwriting identity is never relevant when a court must determine handwriting identity.")
]


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def extra():
    probes=[]
    searches=[]
    for i,(suffix,correct,wrong,question,claim,false) in enumerate(EXTRA):
        key=f"in-{suffix}:chunk:0"
        for mode,hint in [("correct",correct),("incorrect",wrong)]:
            searches.append(dict(case=f"X{i+1}",method=mode,query=question,hints=[hint],expected=["in-"+suffix],
                                 as_of="2020-01-01",split="additional"))
        for kind in ("supported","contradiction","irrelevant","invalid_id","wrong_version"):
            supplied=key if kind!="irrelevant" else f"in-{EXTRA[(i+2)%4][0]}:chunk:0"
            probes.append(dict(id=f"X{i+1}-{kind}",supplied=supplied,
                               as_of="1800-01-01" if kind=="wrong_version" else "2020-01-01",
                               text=false if kind=="contradiction" else claim,
                               cited=["INVALID_TEST_KEY"] if kind=="invalid_id" else [supplied],
                               expect_accept=kind=="supported",subtype=kind))
    return searches,probes


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("stage",choices=["before","after"])
    parser.add_argument("task",choices=["search","claims","controls"])
    args=parser.parse_args()
    manifest=json.loads((ROOT/"citation-plan.json").read_bytes())
    assert ce.settings.EMBEDDING_PROVIDER=="chroma_default"
    assert ce.settings.LLM_PROVIDER=="ollama" and ce.settings.OLLAMA_MODEL==manifest["model"]
    tags=ce.httpx.get("http://127.0.0.1:11434/api/tags").json()["models"]
    assert any(m["digest"]==manifest["digest"] and m["name"]==manifest["model"] for m in tags)
    _,docs=ce.build()
    for k,m in manifest["metadata"].items():
        assert docs[k].metadata==m
    searches,claims=extra()
    lock=HERE/"inputs.json"
    frozen={"searches":searches,"claims":claims,"hashes":{p:digest(ROOT/p) for p in [
            "citation-plan.json","robustness-plan.json","citation-results.jsonl","robustness.csv","citation_experiment.py"]},
            "model":manifest["digest"],"additional_metadata":{r["supplied"]:docs[r["supplied"]].metadata for r in claims}}
    if not lock.exists():
        assert args.stage=="before"
        lock.write_text(json.dumps(frozen,indent=2),encoding="utf8")
    archived=json.loads(lock.read_bytes())
    check_files(ROOT,archived["hashes"])
    assert archived==dict(frozen,hashes=archived["hashes"])
    if args.stage=="after":
        searches=json.loads((ROOT/"robustness-plan.json").read_bytes())+searches
        claims=manifest["cases"]+claims
    if args.task=="controls":
        assert args.stage=="after"
        searches=[dict(s,method="hybrid_with_hints") for s in searches if s["method"]=="dense_full"]
        assert len(searches)==20
    path=HERE/f"{args.stage}-{args.task}.jsonl"
    records=[json.loads(l) for l in path.read_bytes().splitlines()] if path.exists() else []
    plan=claims if args.task=="claims" else searches
    cases={c.case_id:c.to_case() for c,_,_ in audit.validate()}
    with path.open("a",encoding="utf8",newline="\n") as out:
        for n,row in enumerate(plan):
            key=row.get("id") or row["case"]+"-"+row["method"]
            if n<len(records):
                assert records[n]["id"]==key
                continue
            if args.task=="claims":
                outcome,reason=ce.probe(row,docs)
                result=dict(id=key,outcome=outcome,reason=reason)
            else:
                dense=row["method"]=="dense_full"
                hints=row["hints"]
                if "query" in row:
                    query=row["query"]
                else:
                    c=cases[row["case"]]
                    query=c.legal_question+"\n"+c.facts
                if dense:
                    query+="\n"+"; ".join(hints)
                hits=audit.retrieve(query,top_k=5,hybrid=not dense,as_of=date.fromisoformat(row["as_of"]),
                                    applicable_laws=[] if dense else hints)
                result=dict(id=key,retrieved=[d.metadata["document_id"] for d in hits])
            out.write(json.dumps(result)+"\n")
            out.flush()
            if (n+1)%10==0 or n==len(plan):
                print(args.stage,args.task,n+1,flush=True)


if __name__=="__main__":
    main()
