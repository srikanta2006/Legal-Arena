"""Keep the reviewed public index in the image, independent of session state."""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

from app.config import settings
from app.rag.seed import load_sections
from app.rag.ingest import split_documents, ingest_documents
from app.rag.vectorstore import get_vectorstore


def verify_index(seed=False):
    rows = load_sections()
    chunks = split_documents(rows)
    expected = {d.metadata["chunk_id"]: d for d in chunks}
    if (len(rows), len(expected)) != (125, 288):
        raise RuntimeError("Unexpected corpus revision")
    store = get_vectorstore()
    manifest = Path(settings.CHROMADB_DIR) / "corpus.sha256"
    digest = hashlib.sha256(json.dumps(rows, sort_keys=True).encode()).hexdigest()
    if seed and not store.get(limit=1)["ids"]:
        ingest_documents(rows)
    actual = store.get(include=["documents", "metadatas"])
    if set(actual["ids"]) != expected.keys():
        raise RuntimeError("Incomplete index. Rebuild in a fresh image.")
    for key, body, meta in zip(actual["ids"], actual["documents"], actual["metadatas"], strict=True):
        doc = expected[key]
        if doc.page_content != body or doc.metadata != meta:
            raise RuntimeError("Corpus or provenance mismatch")
    if not store.similarity_search("registration of information", k=1):
        raise RuntimeError("No retrieval result")
    if seed:
        manifest.write_text(digest, encoding="ascii")
    elif manifest.read_text(encoding="ascii") != digest:
        raise RuntimeError("Index revision mismatch")
    return digest


def check_storage():
    paths = [settings.MOOT_DB]
    if settings.OBSERVABILITY_ENABLED:
        paths.append(settings.OBSERVABILITY_DB)
    for path in paths:
        Path(path).parent.mkdir(parents=True, exist_ok=True)
        db = sqlite3.connect(path, timeout=2)
        try:
            db.execute("BEGIN IMMEDIATE")
            db.execute("CREATE TABLE IF NOT EXISTS readiness_probe (id INTEGER)")
        finally:
            db.rollback()
            db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", action="store_true")
    print(verify_index(parser.parse_args().seed))
