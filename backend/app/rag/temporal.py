"""Decision-date constraints. A proxy date is never proof of an edition."""
from datetime import date

# Introductory dates for electronic evidence and the replacement criminal codes.
STARTS = {"in-iea-s65A": 20001017, "in-iea-s65B": 20001017}
MODERN = {"BNS", "BNSS", "BSA"}


def eligible(meta, as_of: date, *, strict=False):
    day = int(as_of.strftime("%Y%m%d"))
    if meta.get("document_type") == "Judgment":
        decided = meta.get("decision_date")
        return bool(decided and date.fromisoformat(decided) <= as_of)
    if strict and not meta.get("verified_interval"):
        return False
    start = meta.get("available_from") or STARTS.get(meta["document_id"])
    if not start:
        start = 20240701 if meta.get("code") in MODERN else int(meta.get("year", 0)) * 10000
    return bool(start and start <= day <= meta.get("available_until", 99991231))


def dated_filter(store, where, as_of, strict):
    rows = store.get(where=where, include=["metadatas"])
    ids = sorted({m["document_id"] for m in rows["metadatas"]
                  if eligible(m, as_of, strict=strict)})
    if not ids:
        return None
    allowed = {"document_id": {"$in": ids}}
    return {"$and": [where, allowed]} if where else allowed
