from datetime import date
from typing import Any

from langchain_core.documents import Document

from app.rag.hybrid import fuse, lexical
from app.rag.legislation import authority_key, clause_requests, clause_score, scope
from app.rag.temporal import dated_filter
from app.config import settings
from app.rag.vectorstore import get_vectorstore


class RetrievalUnavailable(Exception):
    """The configured legal index could not complete a read."""


def _read(operation, **kwargs):
    try:
        return operation(**kwargs)
    except Exception:
        raise RetrievalUnavailable() from None


def retrieve(query: str, filters: dict[str, Any] | None = None, top_k: int = -1,
             *, applicable_laws: list[str] | None = None, hybrid: bool = True,
             judgment_context: bool = False, full_context: bool = False,
             as_of: date | None = None, strict_dates: bool = False,
             clause_context: bool = False) -> list[Document]:
    """Keep the best matching chunk per authority in similarity order."""
    if top_k == -1:
        top_k = settings.RETRIEVER_TOP_K
    if top_k < 1:
        raise ValueError("top_k must be positive")

    store = _read(get_vectorstore)
    where, pins = scope(query, applicable_laws or [], filters) if hybrid else (filters, set())
    if strict_dates and not as_of:
        raise ValueError("Strict retrieval requires a decision date")
    if as_of:
        where = dated_filter(store, where, as_of, strict_dates)
        if not where:
            return []
    limit = top_k * 4
    candidates = _read(store.similarity_search, query=query, k=limit, filter=where)
    if hybrid:
        rows = _read(store.get, where=where, include=["documents", "metadatas"])
        documents, sparse = lexical(query, rows)
        requests = clause_requests([*(applicable_laws or []), query])
        candidates = fuse(candidates, sparse[:limit], documents, pins, requests)
    seen = set()
    results = []
    for doc in candidates:
        if not as_of and doc.metadata.get("code") == "COI" and doc.metadata.get("available_until"):
            continue
        key = doc.metadata.get("document_id") or doc.page_content
        if key in seen:
            continue
        seen.add(key)
        results.append(doc)
        if len(results) == top_k:
            break
    if hybrid and clause_context and not full_context:
        # Preserve the ranking and each original chunk ID. Multiple subdivisions
        # of one authority can be too far apart to fit a single passage.
        for primary in list(results):
            pair = authority_key(primary.metadata)
            siblings = [d for d in documents if d.metadata.get("document_id")
                        == primary.metadata.get("document_id")]
            for path in requests.get(pair, []):
                def score(doc):
                    return clause_score(doc, {pair: [path]})
                best = max(siblings, key=score, default=primary)
                if score(best) > score(primary) and best not in results:
                    results.append(best)
    if hybrid and judgment_context:
        # Count authorities against top_k, then recover neighbouring directions
        # from the same filtered index. Keep each chunk independently citable.
        selected = {d.metadata["document_id"]: d.metadata["chunk_index"]
                    for d in results if d.metadata.get("document_type") == "Judgment"}
        for doc in documents:
            center = selected.get(doc.metadata.get("document_id"))
            if center is not None and 0 < abs(doc.metadata["chunk_index"] - center) <= 2:
                results.append(doc)
    if hybrid and full_context:
        selected_ids = {doc.metadata.get("document_id") for doc in results}
        present = {doc.metadata.get("chunk_id") for doc in results}
        results.extend(doc for doc in documents if doc.metadata.get("document_id") in selected_ids
                       and doc.metadata.get("chunk_id") not in present)
    return results
