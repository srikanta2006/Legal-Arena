"""Phase 18.3 offline evaluation. Never ingest reference answers or archived targets."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

from app.config import settings
from app.models.benchmark import BenchmarkInput, JudgmentSource, Reference
from app.rag.ingest import split_documents
from app.rag.legislation import references
from app.rag.retriever import retrieve
from app.rag.seed import load_sections
from app.rag.temporal import eligible
from app.rag.vectorstore import get_vectorstore

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data/benchmarks/v1"
REPORT = ROOT / "docs/benchmark-audit-v1-remediated.json"
SPECIAL = {
    "Dowry Prohibition Act 4": "in-dpa-s4",
    "Temporary Suspension of Telecom Services Rules 2017": "in-telecom-r2",
    "Prevention of Insults to National Honour Act 3": "in-honour-s3",
    "NDPS Act 36A(4)": "in-ndps-s36A",
    "Bihar Government Servants Conduct Rules 4A": "in-bihar-r4A",
    "Madras Maintenance of Public Order Act 1949 9(1-A)": "in-madras-s9(1-A)",
}
PREFIX = {"IPC": "ipc-s", "CrPC": "crpc-s", "Indian Evidence Act": "iea-s",
          "Constitution Article": "coi-a"}
# Scope markers in the frozen extracts. These are not semantic entailment tests.
MARKERS = {
    "CrPC 437(3)": "(3)",
    "CrPC 156(3)": "(3)",
    "Constitution Article 25(1)": "(1)",
    "Constitution Article 19(2) (original)": "undermines the security",
    "NDPS Act 36A(4)": "one hundred and eighty days",
    "CrPC 41": "arrest is necessary",
    "CrPC 41(1)(b)": "arrest is necessary",
    "CrPC 154(3)": "(3)",
    "CrPC 167(2)": "(2)",
    "IPC 300 Thirdly": "thirdly",
    "Indian Evidence Act 65B(4)": "(4)",
    "Constitution Article 19(1)(a)": "freedom of speech",
    "Constitution Article 19(1)(b)": "assemble peaceably",
    "Constitution Article 19(1)(g)": "profession",
    "Constitution Article 19(2)": "(2)",
    "Constitution Article 19(3)": "(3)",
    "Constitution Article 19(6)": "(6)",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def validate():
    manifest = json.loads((DATA / "manifest.json").read_bytes())
    tables = []
    for name, schema in (("cases", BenchmarkInput), ("references", Reference),
                         ("sources", JudgmentSource)):
        file = name + ".jsonl"
        raw = (DATA / file).read_bytes()
        if digest(raw) != manifest["sha256"][file]:
            raise ValueError(f"Freeze changed: {file}")
        rows = [schema.model_validate_json(line) for line in raw.splitlines()]
        if [r.case_id for r in rows] != [f"LA-{i:03}" for i in range(1, 21)]:
            raise ValueError(f"Invalid case IDs: {file}")
        tables.append(rows)
    triples = list(zip(*tables, strict=True))
    for case, ref, source in triples:
        path = (ROOT / source.path).resolve()
        if (not path.is_relative_to(ROOT / "data") or digest(path.read_bytes()) != source.sha256
                or ref.target_document_id != source.document_id
                or max(source.fact_pages + source.holding_pages) > source.page_count
                or case.applicable_laws != ref.relevant_authorities):
            raise ValueError(f"Broken cross-reference: {case.case_id}")
        payload = case.to_case().model_dump_json().casefold()
        if any(value.casefold() in payload for value in (
                source.case_name, source.citation, source.url, ref.actual_outcome,
                ref.critical_error, *ref.required_points)):
            raise ValueError(f"Literal answer leakage: {case.case_id}")
    return triples


def check_index(seed, index):
    expected = {d.metadata["chunk_id"]: (d.page_content, d.metadata)
                for d in split_documents(seed)}
    actual = dict(zip(index["ids"], zip(index["documents"], index["metadatas"], strict=True),
                      strict=True))
    changed = [key for key in expected.keys() | actual.keys() if expected.get(key) != actual.get(key)]
    if changed:
        raise ValueError(f"Index differs from seed in {len(changed)} chunks. Check {sorted(changed)[:3]}")
    return digest(json.dumps(actual, sort_keys=True).encode())


def provision(label, corpus):
    if label in SPECIAL:
        key = SPECIAL[label]
        if key not in corpus:
            return key, "absent"
        if MARKERS.get(label, "") not in corpus[key]["text"].lower():
            return key, "missing wording"
        return key, "present"
    match = re.fullmatch(r"(IPC|CrPC|Indian Evidence Act|Constitution Article) (\d+[A-Z]?)(.*)", label)
    if not match:
        return None, "absent"
    name, number, suffix = match.groups()
    key = "in-" + PREFIX[name] + number
    if key == "in-coi-a19":
        versions = [k for k in corpus if k.startswith(key + "-")]
        if key not in corpus and len(versions) == 1:
            key = versions[0]
    if suffix.endswith("(original)") and not key.endswith("-original"):
        return key, "wrong edition"
    if key not in corpus:
        return key, "absent"
    if suffix and label not in MARKERS:
        raise ValueError(f"Unreviewed clause {label}")
    if MARKERS.get(label, "") not in corpus[key]["text"].lower():
        return key, "missing wording"
    return key, "present"


def target_ids(source, corpus):
    def normal(value):
        return re.sub(r"[^a-z0-9]", "", value.lower())

    return sorted(key for key, row in corpus.items()
                  if key == source.document_id or row["metadata"]["pdf_sha256"] == source.sha256
                  or row["metadata"]["source"] == source.url
                  or normal(source.citation) == normal(row["metadata"]["citation"])
                  or normal(source.case_name) == normal(row["metadata"]["case_name"]))


def audit_case(case, ref, source, corpus):
    trial = case.to_case()
    docs = retrieve(trial.legal_question + "\n" + trial.facts, top_k=5,
                    applicable_laws=trial.applicable_laws, as_of=source.decision_date,
                    clause_context=True)
    hits = list(dict.fromkeys(doc.metadata["document_id"] for doc in docs))
    overlaps = target_ids(source, corpus)
    quotes = [k for k in overlaps if corpus[k]["metadata"].get("quotation_only")]
    targets = sorted(set(overlaps) - set(quotes))
    available = {k: row for k, row in corpus.items()
                 if eligible(row["metadata"], source.decision_date)}
    mapped, gaps = {}, {}
    for label in ref.relevant_authorities:
        key, status = provision(label, available)
        if status == "present":
            mapped[label] = key
        else:
            gaps[label] = status
    expected = sorted(set(mapped.values()))
    returned = {}
    for doc in docs:
        returned.setdefault(doc.metadata["document_id"], doc.page_content.lower())
    missing_markers = [label for label, key in mapped.items() if key in returned
                       and MARKERS.get(label, "") not in returned[key]]
    later = [key for key in hits if corpus[key]["metadata"]["year"] > source.decision_date.year]
    return dict(case_id=case.case_id, split=ref.split, mapped=mapped, gaps=gaps,
                missing_after_context=[label for label in missing_markers
                                       if not any(d.metadata["document_id"] == mapped[label]
                                                  and MARKERS[label] in d.page_content.lower()
                                                  for d in docs)],
                chunk_ids=[doc.metadata.get("chunk_id") for doc in docs],
                statute_quote_hits=sorted(set(hits) & set(quotes)),
                outside_date_bounds=sorted(set(hits) - set(available)),
                missing_markers_in_top_chunks=missing_markers,
                available_ids=expected, top5=hits, missed_ids=sorted(set(expected) - set(hits)),
                target_ids=targets, target_hits=sorted(set(hits) & set(targets)),
                later_year_hits=later, unrecognised_laws=[
                    law for law in trial.applicable_laws if not references(law)[0]],
                historical_status="unverified" if mapped else "no usable provision")


def summarize(rows):
    return dict(cases=len(rows), complete_text_scope=sum(not r["gaps"] for r in rows),
                mapped_labels=sum(len(r["mapped"]) for r in rows),
                label_gaps=sum(len(r["gaps"]) for r in rows),
                available_case_authorities=sum(len(r["available_ids"]) for r in rows),
                retrieved_case_authorities=sum(len(r["available_ids"]) - len(r["missed_ids"])
                                               for r in rows),
                target_hits=sum(bool(r["target_hits"]) for r in rows),
                later_year_cases=sum(bool(r["later_year_hits"]) for r in rows))


def main():
    triples = validate()
    seed = load_sections()
    corpus = {row["metadata"]["document_id"]: row for row in seed}
    if len(corpus) != len(seed):
        raise ValueError("Duplicate authority IDs")
    if settings.EMBEDDING_PROVIDER != "chroma_default":
        raise ValueError("Use the local chroma_default embedding configuration")
    index = get_vectorstore().get(include=["documents", "metadatas"])
    fingerprint = check_index(seed, index)
    rows = [audit_case(*triple, corpus) for triple in triples]
    report = dict(version="1.0.0", index_sha256=fingerprint, authorities=len(seed),
                  manifest_sha256=digest((DATA / "manifest.json").read_bytes()),
                  summary={s: summarize([r for r in rows if r["split"] == s])
                           for s in ("development", "holdout")},
                  chunks=len(index["ids"]), embeddings=settings.EMBEDDING_PROVIDER,
                  status_counts=Counter(status for row in rows for status in row["gaps"].values()),
                  cases=rows)
    REPORT.write_bytes((json.dumps(report, indent=2, sort_keys=True) + "\n").encode())
    for row in rows:
        print(row["case_id"], len(row["mapped"]), len(row["gaps"]), row["missed_ids"],
              row["target_hits"], row["later_year_hits"])
    print(report["status_counts"])


if __name__ == "__main__":
    main()
