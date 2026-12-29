"""BM25 over the filtered local collection, combined with Chroma by rank."""
import math
import re
from collections import Counter, defaultdict

from langchain_core.documents import Document
from app.rag.legislation import authority_key, clause_score

STOP = set("a an and are as at be by can do does for from how i in is it of on or the to under what when which who with".split())


def tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in STOP]


def lexical(query, rows):
    documents = []
    counts = []
    frequency = Counter()
    for text, meta in zip(rows["documents"], rows["metadatas"], strict=True):
        terms = Counter(tokens(text + " " + meta.get("case_name", "")))
        frequency.update(terms.keys())
        counts.append(terms)
        documents.append(Document(page_content=text, metadata=meta))
    n = len(documents)
    if not n:
        return [], []
    avg = max(1, sum(sum(c.values()) for c in counts) / n)
    weights = {t: math.log(1 + (n - frequency[t] + 0.5) / (frequency[t] + 0.5))
               for t in sorted(set(tokens(query))) if frequency[t]}
    scores = []
    for terms in counts:
        norm = 1.2 * (0.25 + 0.75 * sum(terms.values()) / avg)
        scores.append(sum(w * terms[t] * 2.2 / (terms[t] + norm) for t, w in weights.items()))
    ranked = [documents[i] for i in sorted(range(n), key=scores.__getitem__, reverse=True) if scores[i]]
    return documents, ranked


def fuse(dense, sparse, documents, pins, requests=None):
    scores = defaultdict(float)
    chunks = {}
    for ranking, weight in ((dense, 2), (sparse, 1)):
        for rank, doc in enumerate(ranking, 1):
            key = doc.metadata.get("chunk_id") or (doc.metadata.get("document_id"), doc.page_content)
            scores[key] += weight / (2 + rank)
            chunks[key] = doc
    ranked = [chunks[key] for key in sorted(scores, key=scores.__getitem__, reverse=True)]
    # Include exact citations even when neither search returned their chunks.
    if pins:
        pinned = [d for d in ranked + documents if authority_key(d.metadata) in pins]
        if requests:
            pinned.sort(key=lambda doc: clause_score(doc, requests), reverse=True)
        return pinned + ranked
    return ranked
