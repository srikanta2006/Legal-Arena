"""Controlled verifier probes only. Negative mutations are test data, never legal guidance."""
import hashlib
import json
import random
from collections import Counter
from datetime import date
import sys
from pathlib import Path

OUT = Path(__file__).resolve().parent
sys.path.insert(0, str(OUT.parent / "backend"))
import httpx
from app.config import settings
from app.rag.citations import evidence, verify_argument, CitationError
from app.rag.claims import verify_claims, UnsupportedClaim, ReviewUnavailable
from app.rag.temporal import eligible
from app.rag.seed import load_sections
from app.rag.ingest import split_documents
from app.models.schemas import AgentOutput, StrategyMemory
from app.rag.vectorstore import get_vectorstore
from app.services.llm import ProviderLimitError, ProviderUnavailable
from audit_benchmark import check_index

# Each row contains a corpus suffix and a text-derived paraphrase.
# A third field, if present, is a deliberately FALSE test mutation.
ITEMS = [
 ("45-s20", "An act by a child younger than seven is not an offence."),
 ("45-s21", "A child above seven but below twelve commits no offence if the child lacks the maturity to judge the nature and consequences of the conduct on that occasion.",
  "Every child below twelve is exempt regardless of maturity."),
 ("45-s22", "An act is not an offence if unsoundness of mind at that time made the person incapable of knowing the nature of the act."),
 ("45-s23", "An act is not an offence if involuntary intoxication administered against the will of the person made them incapable of knowing the nature of the act at that time.",
  "Voluntary intoxication alone always excuses a criminal act."),
 ("45-s34", "An act done in the exercise of the right of private defence is not an offence."),
 ("45-s100", "Causing death by an act intended to cause death constitutes culpable homicide.",
  "Culpable homicide always requires an intention to cause death."),
 ("45-s103", "Murder is punishable by death or life imprisonment with additional liability to a fine."),
 ("45-s114", "Causing bodily pain to another person constitutes hurt.",
  "Bodily pain alone cannot constitute hurt unless disease also results."),
 ("45-s126", "Obstructing a private way over land in the good faith belief that one may lawfully obstruct it falls within the exception to wrongful restraint."),
 ("46-s38", "An arrested person may meet an advocate of choice during police interrogation but has no entitlement to continuous presence under this safeguard.",
  "An arrested person has a right to have an advocate present throughout police interrogation."),
 ("46-s47", "Anyone making a warrantless arrest must immediately communicate full particulars of the offence or the other grounds for arrest to the arrested person."),
 ("46-s48", "The person making an arrest under this procedure must immediately notify both a nominated contact and the designated district police officer about the arrest and place of detention.",
  "The arresting officer need never notify the designated district police officer of the arrest."),
 ("46-s58", "Absent a special magistrate order, detention by police after a warrantless arrest must be reasonable and may not exceed twenty four hours excluding necessary travel to the magistrate court."),
 ("47-s57", "A document itself produced for inspection by the court is primary evidence.",
  "A document itself produced for court inspection is always secondary evidence."),
 ("47-s58", "Secondary evidence includes certified copies provided under the prescribed provisions."),
 ("47-s62", "Electronic record contents may be proved in accordance with the prescribed statutory procedure for those records.",
  "The contents of electronic records can never be proved."),
 ("47-s104", "A person seeking judgment on a legal right that depends on facts they assert must prove those facts."),
 ("47-s105", "The burden of proof lies on the person who would fail if neither side gave any evidence.",
  "The burden of proof always lies on the person who would win if neither side gave evidence."),
 ("47-s109", "A person bears the burden of proving a fact especially within their knowledge."),
 ("47-s124", "A court may find a person incompetent to testify when illness prevents them from understanding questions.",
  "Extreme old age automatically disqualifies a witness regardless of their ability to understand and answer questions.")
]


def build():
    rows = load_sections()
    db = get_vectorstore().get(include=["documents", "metadatas"])
    assert check_index(rows, db) == json.loads((OUT/"retrieval-audit.json").read_bytes())["index_sha256"]
    docs = {d.metadata["chunk_id"]:d for d in split_documents(rows)}
    keys = [f"in-2023-{r[0]}:chunk:0" for r in ITEMS]
    assert len(set(keys)) == 20
    plan = []
    for i, (_, statement, *negative) in enumerate(ITEMS):
        k = keys[i]
        for category in ("supported","irrelevant","invalid_id","wrong_version","unsupported"):
            supplied = keys[(i+10)%20] if category=="irrelevant" else k
            when = "2022-01-01" if category=="wrong_version" else "2025-01-01"
            assert eligible(docs[supplied].metadata,date.fromisoformat(when)) == (category!="wrong_version")
            cited = [supplied]
            text, kind = statement, category
            if category=="invalid_id":
                cited = [f"INVALID_TEST_KEY_{i+1:02d}"]
                assert cited[0] not in docs
            if category=="unsupported":
                if negative:
                    text,kind = negative[0],"contradiction"
                else:
                    cited,kind = [],"uncited"
            plan.append(dict(id=f"{i+1:02d}-{kind}",category=category,subtype=kind,
                             expect_accept=category=="supported",text=text,as_of=when,
                             supplied=supplied,cited=cited))
    random.Random(2301).shuffle(plan)
    assert len(plan)==100 and len(set(r["id"] for r in plan))==100
    return plan, docs


def probe(row,docs):
    doc=docs[row["supplied"]]
    allowed=evidence([doc])
    candidate=AgentOutput(argument=row["text"],sources=row["cited"],memory=StrategyMemory())
    try:
        _,sources,_=verify_argument(candidate,allowed)
    except CitationError:
        return "reject","identity_or_prose"
    try:
        verify_claims([row["text"]],sources,case_record={
            "facts":"This is an abstract exercise with no disputed facts.",
            "question":"Does the supplied provision support this proposition as of "+row["as_of"]+"?",
            "as_of":row["as_of"]})
        return "accept","passed"
    except UnsupportedClaim as exc:
        return "reject",exc.reason
    except (ReviewUnavailable,ProviderUnavailable,ProviderLimitError) as exc:
        return "unavailable",type(exc).__name__


def main():
    assert settings.LLM_PROVIDER=="ollama" and settings.OLLAMA_MODEL=="llama3:latest"
    assert settings.EMBEDDING_PROVIDER=="chroma_default"
    model=next(m for m in httpx.get("http://127.0.0.1:11434/api/tags").json()["models"]
               if m["name"]==settings.OLLAMA_MODEL)
    plan,docs=build()
    snapshot=dict(model=model["name"],digest=model["digest"],seed=2301,
                  script=hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),cases=plan,
                  metadata={r["supplied"]:docs[r["supplied"]].metadata for r in plan})
    manifest=OUT/"citation-plan.json"
    if manifest.exists():
        assert json.loads(manifest.read_bytes())==snapshot
    else:
        manifest.write_text(json.dumps(snapshot,indent=2),encoding="utf8")
    path=OUT/"citation-results.jsonl"
    done=[json.loads(l) for l in path.read_bytes().splitlines()] if path.exists() else []
    assert [r["id"] for r in done]==[r["id"] for r in plan[:len(done)]]
    with path.open("a",encoding="utf8",newline="\n") as out:
        for row in plan[len(done):]:
            outcome,reason=probe(row,docs)
            dated=eligible(docs[row["supplied"]].metadata,date.fromisoformat(row["as_of"]))
            result=dict(id=row["id"],outcome=outcome,reason=reason,
                        with_date_filter=outcome if dated else "reject")
            out.write(json.dumps(result)+"\n")
            out.flush()
            done.append(result)
            if len(done)%10==0:
                print(len(done),Counter(r["outcome"] for r in done),flush=True)


if __name__=="__main__":
    main()
