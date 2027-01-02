from datetime import date
from app import observability as obs
from typing import Any

from langchain_core.documents import Document

from app.rag.hybrid import fuse, lexical
from app.rag.legislation import authority_key, clause_requests, clause_score, scope, references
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
    with obs.span("retrieval", temporal=as_of is not None,
                  legislation=bool(applicable_laws)) as counts:
        docs = _retrieve(query, filters, top_k, applicable_laws, hybrid, judgment_context,
                         full_context, as_of, strict_dates, clause_context, counts)
        counts.update(retrieval_count=len({d.metadata.get("document_id", d.page_content) for d in docs}),
                      chunks=len(docs))
        return docs


def _retrieve(query, filters, top_k, applicable_laws, hybrid, judgment_context, full_context,
              as_of, strict_dates, clause_context, counts):
    """Keep the best matching chunk per authority in similarity order."""
    if top_k == -1:
        top_k = settings.RETRIEVER_TOP_K
    if top_k < 1:
        raise ValueError("top_k must be positive")

    store = _read(get_vectorstore)
    where, pins = scope(query, applicable_laws or [], filters) if hybrid else (filters, set())
    hints = set()
    # Clause expansion is an explicit lookup of the requested provisions.
    # Otherwise keep the declared statute scope but rank by query first.
    if hybrid and applicable_laws and not clause_context:
        _, direct = scope(query, applicable_laws, filters, pin_supplied=False)
        hints, pins = pins - direct, direct
    if strict_dates and not as_of:
        raise ValueError("Strict retrieval requires a decision date")
    if as_of:
        where = dated_filter(store, where, as_of, strict_dates)
        if not where:
            return []
    limit = top_k * 4
    candidates = _read(store.similarity_search, query=query, k=limit, filter=where)
    counts["dense"] = len(candidates)
    if hybrid:
        rows = _read(store.get, where=where, include=["documents", "metadatas"])
        documents, sparse = lexical(query, rows)
        counts["sparse"] = len(sparse[:limit])
        requests = clause_requests([*(applicable_laws or []), query])
        candidates = fuse(candidates, sparse[:limit], documents, pins, requests)
        if hints and candidates:
            # Protect the independent lead. Boost only authorities actually
            # found by dense or lexical search, preserving source metadata.
            boosted = [d for d in candidates if authority_key(d.metadata) in hints]
            missing = hints - {authority_key(d.metadata) for d in boosted}
            if missing and top_k > 1:
                # One bounded expansion for long statutes and judgments whose
                # chunks crowd other authorities out of the initial rankings.
                # Keep the original lead and ordinary ranking unchanged.
                depth = limit * 5
                deeper = _read(store.similarity_search, query=query, k=depth, filter=where)
                counts.update(dense=len(deeper), sparse=len(sparse[:depth]))
                reserve = fuse(deeper, sparse[:depth], documents, set())
                boosted.extend(d for d in reserve if authority_key(d.metadata) in missing)
            boosted.sort(key=lambda d: clause_score(d, requests), reverse=True)
            lead = [d for d in candidates if authority_key(d.metadata) in pins]
            candidates = (lead or candidates[:1]) + boosted + candidates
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
