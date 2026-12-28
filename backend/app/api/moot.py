from contextlib import contextmanager
import logging

from fastapi import APIRouter, Header, HTTPException, Body

from app.graph import moot
from app.models.moot import Help, Move, Session, Start
from app.services import moot_help
from app.rag.claims import ReviewUnavailable
from app.rag.citations import CitationError
from app.services import case_service, moot_store
from app.services.llm import ProviderLimitError

router = APIRouter(prefix="/api/moot", tags=["Moot Court"])


@contextmanager
def public_errors():
    try:
        yield
    except HTTPException:
        raise
    except moot.InvalidArgument as exc:
        raise HTTPException(422, str(exc)) from None
    except ProviderLimitError:
        raise HTTPException(429, "Provider limit reached. Retry later.") from None
    except ReviewUnavailable:
        raise HTTPException(503, "Evidence review unavailable. Retry later.") from None
    except CitationError:
        raise HTTPException(422, "Use only the selected authority and supported facts. Omit inline citations.") from None
    except Exception as exc:
        logging.getLogger(__name__).warning("Moot move failed (%s)", type(exc).__name__)
        raise HTTPException(503, "Could not complete this step. Retry from the saved turn.") from None


@router.post("")
def start(request: Start):
    case = case_service.get_case(request.case_id)
    if not case:
        raise HTTPException(404, "Case not found.")
    with public_errors():
        session = moot.start(case, request.side, request.level)
        return dict(token=moot_store.save_new(session), session=session)


@router.get("")
def resume(x_moot_session: str = Header()) -> Session:
    return moot_store.read(x_moot_session)


@router.post("/advance")
def advance(move: Move, x_moot_session: str = Header()) -> Session:
    with public_errors():
        with moot_store.checkpoint(x_moot_session, move.revision) as session:
            moot.advance(session, move.argument)
        return session


@router.post("/library")
def library(query: str = Body(embed=True, min_length=2, max_length=150),
            x_moot_session: str = Header()):
    moot_store.read(x_moot_session)
    return moot_help.search(query)


@router.post("/help")
def assistance(request: Help, x_moot_session: str = Header()):
    with public_errors():
        with moot_store.checkpoint(x_moot_session, request.revision) as session:
            result = moot_help.assist(session, request)
        return dict(session=session, **result)
