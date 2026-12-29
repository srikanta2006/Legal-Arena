from pathlib import Path
import json
import hashlib

from app.rag.ingest import ingest_documents

ROOT = Path(__file__).resolve().parents[3] / "data" / "statutes"

# Only these reviewed rule fragments may use a benchmark PDF for provenance.
# Extending either excerpt requires fresh leakage review before ingestion.
RULE_FRAGMENTS = {
    "in-madras-s9(1-A)": "8fb3bcea62ba748d6cb58f7649faab8c4641bf17e44a77baca02942d24ca6b93",
    "in-bihar-r4A": "1c471181b8305a31330b80d8adfd582ee696d8d41a91afe4268bd34d631577e3",
}


def check_fragment(row):
    meta = row["metadata"]
    expected = RULE_FRAGMENTS.get(meta["document_id"])
    if (not meta.get("quotation_only") or meta["document_type"] != "Statute"
            or hashlib.sha256(row["text"].encode()).hexdigest() != expected):
        raise ValueError("Unreviewed judgment-derived legislation")


def load_sections():
    records = {}
    hashes = {}
    files = [ROOT / "sections.jsonl", ROOT.parent / "historical.jsonl", ROOT.parent / "additional.jsonl"]
    supplement = ROOT / "supplement.jsonl"
    for path, line in ((p, line) for p in [*files, supplement]
                       for line in p.read_text(encoding="utf-8").splitlines()):
        row = json.loads(line)
        meta = row["metadata"]
        code = meta["code"]
        if code not in {"BNS", "BNSS", "BSA", "IPC", "CRPC", "IEA", "ARNESH", "LALITA",
                        "ARJUN", "CHAIN", "COI", "DPA", "HONOUR", "NDPS", "TELECOM", "BIHAR", "MADRAS"}:
            raise ValueError(code)
        folder = ROOT.parent / "landmark_cases" if meta["document_type"] == "Judgment" else ROOT
        pdf = folder / f"{code.lower()}.pdf"
        if "source_file" in meta:
            pdf = (ROOT.parents[1] / meta["source_file"]).resolve()
        if not pdf.is_relative_to(ROOT.parent) or pdf.suffix != ".pdf":
            raise ValueError("Invalid source path")
        if pdf.is_relative_to(ROOT.parent / "benchmarks") or meta.get("quotation_only"):
            check_fragment(row)
        if pdf not in hashes:
            hashes[pdf] = hashlib.sha256(pdf.read_bytes()).hexdigest()
        if hashes[pdf] != meta["pdf_sha256"]:
            raise ValueError(f"Source PDF changed for {code}")
        key = meta["document_id"]
        if key in records and not (path == supplement and key in {"in-crpc-s41", "in-coi-a19"}):
            raise ValueError(f"Duplicate authority {key}")
        records[key] = row
    return list(records.values())


if __name__ == "__main__":
    rows = load_sections()
    print(f"Indexed {len(rows)} authorities in {ingest_documents(rows)} chunks")
