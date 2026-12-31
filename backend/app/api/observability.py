"""Operator summaries and independently authorized trial history."""
from hmac import compare_digest
from time import time
from typing import Literal
from collections import Counter

from fastapi import APIRouter, HTTPException, Query, Request
from app import observability as obs
from app.config import settings
from app.observability.metrics import summaries, aggregate
from app.observability.storage import database
from app.services import case_service, limits, moot_store

router = APIRouter(prefix="/api/observability")
MAX_ROWS = 25000


def access(request):
    limits.limit(limits.client(request), "monitor", settings.REPORTS_PER_MINUTE)
    if not settings.OBSERVABILITY_ENABLED:
        raise HTTPException(404, "Monitoring disabled.")
    token = request.headers.get("x-moot-session")
    if token:
        session = moot_store.read(token)
        return "debate", session.debate_id
    case = request.headers.get("x-case-id")
    if case:
        case_service.authorize(case, request.headers.get("x-case-token", ""))
        return "case_key", obs.identity(case)
    secret = settings.OBSERVABILITY_OPERATOR_TOKEN
    if not settings.OBSERVABILITY_DASHBOARD_ENABLED or not secret:
        raise HTTPException(404, "Operator access is disabled.")
    supplied = request.headers.get("authorization", "")
    if not compare_digest(supplied.encode(), ("Bearer "+secret).encode()):
        raise HTTPException(403, "Operator credential required.")
    return None, None


def read(request, days, debate=None):
    column, key = access(request)
    query = "SELECT body FROM events WHERE ts >= ?"
    args = [time()-86400*min(days,settings.OBSERVABILITY_RETENTION_DAYS)]
    if column:
        query += " AND "+column+"=?"
        args.append(key)
    if debate:
        query += " AND debate=?"
        args.append(debate)
    query += " ORDER BY ts DESC,rowid DESC LIMIT ?"
    try:
        with database() as db:
            rows = db.execute(query, [*args, MAX_ROWS+1]).fetchall()
        parsed = [obs.Event.model_validate_json(row[0]) for row in rows[:MAX_ROWS]]
    except Exception:
        raise HTTPException(503, "Operational records unavailable.") from None
    return parsed, len(rows)>MAX_ROWS, column is None


@router.get("/trials/{debate}")
def timeline(request: Request, debate: str, offset: int = Query(0,ge=0)):
    rows, truncated, _ = read(request, settings.OBSERVABILITY_RETENTION_DAYS, debate)
    if not rows:
        raise HTTPException(404, "Trial unavailable.")
    rows.reverse()
    # Strip internal correlation fields from browser responses.
    return dict(total=len(rows), truncated=truncated, events=[
        e.model_dump(exclude_none=True, exclude={"case_id","request_id","campaign_id","debate_id"})
        for e in rows[offset:offset+500]])


@router.get("/overview")
def overview(request: Request, days: int = Query(7,ge=1,le=90), offset: int = Query(0,ge=0),
             limit: int = Query(15,ge=1,le=50), mode: Literal["simulation","moot","evaluation"] | None=None,
             level: Literal["guided","assisted","expert"] | None=None,
             provider: Literal["groq","ollama","openai"] | None=None,
             status: str = Query("", max_length=20), model: str = Query("",max_length=96),
             campaign: str = Query("",max_length=32)):
    rows, truncated, operator = read(request, days)
    all_trials = list(summaries(rows))
    selected = [(t, items) for t,items in all_trials if
                (not mode or t["mode"]==mode) and (not level or t["level"]==level)
                and (not provider or t["provider"]==provider) and (not status or t["status"]==status)
                and (not campaign or t["campaign"]==campaign) and (not model or model in t["models"])]
    selected.sort(key=lambda pair:pair[0]["started"], reverse=True)
    return dict(active=limits.active_count() if operator else None, total=len(selected), truncated=truncated, dropped=obs.dropped if operator else None,
                models=sorted({m for t,_ in all_trials for m in t["models"]}),
                campaigns=sorted({t["campaign"] for t,_ in all_trials if t["campaign"]}),
                request_errors=Counter(e.error_code for e in rows if e.event=="request" and e.error_code),
                trials=[t for t,_ in selected[offset:offset+limit]], metrics=aggregate(selected))
