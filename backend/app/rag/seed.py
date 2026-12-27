from pathlib import Path
import json
import hashlib

from app.rag.ingest import ingest_documents

ROOT = Path(__file__).resolve().parents[3] / "data" / "statutes"


def load_sections():
    records = []
    hashes = {}
    files = [ROOT / "sections.jsonl", ROOT.parent / "historical.jsonl", ROOT.parent / "additional.jsonl"]
    for line in (line for path in files for line in path.read_text(encoding="utf-8").splitlines()):
        row = json.loads(line)
        meta = row["metadata"]
        code = meta["code"]
        if code not in {"BNS", "BNSS", "BSA", "IPC", "CRPC", "IEA", "ARNESH", "LALITA", "ARJUN", "CHAIN", "COI"}:
            raise ValueError(code)
        folder = ROOT.parent / "landmark_cases" if meta["document_type"] == "Judgment" else ROOT
        if code not in hashes:
            hashes[code] = hashlib.sha256((folder / f"{code.lower()}.pdf").read_bytes()).hexdigest()
        if hashes[code] != meta["pdf_sha256"]:
            raise ValueError(f"Source PDF changed for {code}")
        records.append(row)
    return records


if __name__ == "__main__":
    rows = load_sections()
    print(f"Indexed {len(rows)} authorities in {ingest_documents(rows)} chunks")
