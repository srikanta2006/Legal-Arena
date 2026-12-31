from contextlib import contextmanager
import logging

from fastapi import APIRouter, Header, HTTPException, Body, Request
from app.api.routes import owned
from app.services import limits
from app.config import settings

from app.graph import moot
from app.models.moot import Help, Move, Session, Start
from app.services import moot_help
from app.rag.claims import ReviewUnavailable
from app.rag.citations import CitationError
from app.rag.retriever import RetrievalUnavailable
from app.services import moot_store
from app.services.llm import ProviderLimitError, deadline
from app.boundary import Failure
from time import monotonic
from uuid import uuid4
from app import observability as obs

router = APIRouter(prefix="/api/moot", tags=["Moot Court"])


@contextmanager
def public_errors():
    token = deadline.set(monotonic() + settings.TRIAL_TIMEOUT_SECONDS)
    try:
        yield
    except HTTPException:
        raise
    except moot.InvalidArgument as exc:
        raise HTTPException(422, str(exc)) from None
    except ProviderLimitError:
        raise Failure(429, "PROVIDER_QUOTA_EXHAUSTED", "Provider limit reached. Retry later.") from None
    except TimeoutError:
        raise Failure(504, "TRIAL_TIMEOUT", "Turn timed out. Retry from the saved turn.") from None
    except RetrievalUnavailable:
        raise Failure(503, "RETRIEVAL_UNAVAILABLE", "The legal index is unavailable.") from None
    except ReviewUnavailable:
        raise HTTPException(503, "Evidence review unavailable. Retry later.") from None
    except CitationError:
        raise HTTPException(422, "Use only the selected authority and supported facts. Omit inline citations.") from None
    except Exception as exc:
        logging.getLogger(__name__).warning("Moot move failed (%s)", type(exc).__name__)
        raise HTTPException(503, "Could not complete this step. Retry from the saved turn.") from None
    finally:
        deadline.reset(token)


def context(session):
    return obs.scope(mode="moot", debate_id=session.debate_id, level=session.level,
                     case_id=obs.identity(session.case.case_id), provider=settings.LLM_PROVIDER,
                     round=min(3, len(session.history)+1))


@router.post("")
def start(request: Start, http: Request):
    case = owned(http, request.case_id).case
    identity = limits.client(http)
    limits.limit(identity, "start", settings.TRIALS_PER_TEN_MINUTES, 600)
    debate_id = uuid4().hex
    with limits.slot(identity), public_errors(), obs.scope(
            mode="moot", debate_id=debate_id, case_id=obs.identity(case.case_id),
            provider=settings.LLM_PROVIDER, level=request.level):
        session = moot.start(case, request.side, request.level)
        session.debate_id = debate_id
        from app.services import case_service
        with case_service.lock:
            case_service.authorize(case.case_id, http.headers.get("x-case-token", ""))
            token = moot_store.save_new(session)
            obs.emit("trial_started", status="started")
            return dict(token=token, session=session)


@router.get("")
def resume(http: Request, x_moot_session: str = Header(max_length=128)) -> Session:
    limits.limit(limits.client(http), "read", settings.READ_PER_MINUTE)
    session = moot_store.read(x_moot_session)
    with context(session):
        obs.emit("resume")
    return session


@router.post("/advance")
def advance(move: Move, http: Request, x_moot_session: str = Header(max_length=128)) -> Session:
    previous = moot_store.read(x_moot_session)
    with limits.slot(limits.client(http)), public_errors(), context(previous):
        with moot_store.checkpoint(x_moot_session, move.revision) as session:
            limits.limit(x_moot_session, "advance", settings.MOVES_PER_MINUTE)
            if move.argument:
                with obs.span("submission", agent=session.side):
                    moot.advance(session, move.argument)
            else:
                moot.advance(session, move.argument)
        if session.verdict:
            obs.emit("trial_finished")
        return session


@router.post("/library")
def library(query: str = Body(embed=True, min_length=2, max_length=150),
            x_moot_session: str = Header(max_length=128)):
    session = moot_store.read(x_moot_session)
    limits.limit(x_moot_session, "search", settings.SEARCH_PER_MINUTE)
    with public_errors(), context(session):
        return moot_help.search(query)


@router.post("/help")
def assistance(request: Help, http: Request, x_moot_session: str = Header(max_length=128)):
    previous = moot_store.read(x_moot_session)
    with limits.slot(limits.client(http)), public_errors(), context(previous):
        with moot_store.checkpoint(x_moot_session, request.revision) as session:
            limits.limit(x_moot_session, "help", settings.HELP_PER_MINUTE)
            with obs.span("assistance", agent="coach", purpose="assistance"):
                result = moot_help.assist(session, request)
        return dict(session=session, **result)


@router.delete("", status_code=204)
def delete_session(x_moot_session: str = Header(max_length=128)):
    moot_store.delete(x_moot_session)
