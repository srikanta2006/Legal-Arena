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


@router.post("")
def start(request: Start, http: Request):
    case = owned(http, request.case_id).case
    identity = limits.client(http)
    limits.limit(identity, "start", settings.TRIALS_PER_TEN_MINUTES, 600)
    with limits.slot(identity), public_errors():
        session = moot.start(case, request.side, request.level)
        from app.services import case_service
        with case_service.lock:
            case_service.authorize(case.case_id, http.headers.get("x-case-token", ""))
            return dict(token=moot_store.save_new(session), session=session)


@router.get("")
def resume(http: Request, x_moot_session: str = Header(max_length=128)) -> Session:
    limits.limit(limits.client(http), "read", settings.READ_PER_MINUTE)
    return moot_store.read(x_moot_session)


@router.post("/advance")
def advance(move: Move, http: Request, x_moot_session: str = Header(max_length=128)) -> Session:
    moot_store.read(x_moot_session)
    with limits.slot(limits.client(http)), public_errors():
        with moot_store.checkpoint(x_moot_session, move.revision) as session:
            limits.limit(x_moot_session, "advance", settings.MOVES_PER_MINUTE)
            moot.advance(session, move.argument)
        return session


@router.post("/library")
def library(query: str = Body(embed=True, min_length=2, max_length=150),
            x_moot_session: str = Header(max_length=128)):
    moot_store.read(x_moot_session)
    limits.limit(x_moot_session, "search", settings.SEARCH_PER_MINUTE)
    with public_errors():
        return moot_help.search(query)


@router.post("/help")
def assistance(request: Help, http: Request, x_moot_session: str = Header(max_length=128)):
    moot_store.read(x_moot_session)
    with limits.slot(limits.client(http)), public_errors():
        with moot_store.checkpoint(x_moot_session, request.revision) as session:
            limits.limit(x_moot_session, "help", settings.HELP_PER_MINUTE)
            result = moot_help.assist(session, request)
        return dict(session=session, **result)


@router.delete("", status_code=204)
def delete_session(x_moot_session: str = Header(max_length=128)):
    moot_store.delete(x_moot_session)
