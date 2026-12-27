from typing import Any

from langchain_core.documents import Document

from app.rag.hybrid import fuse, lexical
from app.rag.legislation import scope
from app.config import settings
from app.rag.vectorstore import get_vectorstore


def retrieve(query: str, filters: dict[str, Any] | None = None, top_k: int = -1,
             *, applicable_laws: list[str] | None = None, hybrid: bool = True,
             judgment_context: bool = False, full_context: bool = False) -> list[Document]:
    """Keep the best matching chunk per authority in similarity order."""
    if top_k == -1:
        top_k = settings.RETRIEVER_TOP_K
    if top_k < 1:
        raise ValueError("top_k must be positive")

    store = get_vectorstore()
    where, pins = scope(query, applicable_laws or [], filters) if hybrid else (filters, set())
    limit = top_k * 4
    candidates = store.similarity_search(query=query, k=limit, filter=where)
    if hybrid:
        rows = store.get(where=where, include=["documents", "metadatas"])
        documents, sparse = lexical(query, rows)
        candidates = fuse(candidates, sparse[:limit], documents, pins)
    seen = set()
    results = []
    for doc in candidates:
        key = doc.metadata.get("document_id") or doc.page_content
        if key in seen:
            continue
        seen.add(key)
        results.append(doc)
        if len(results) == top_k:
            break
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
