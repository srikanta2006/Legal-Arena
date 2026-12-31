from fastapi import APIRouter, Request, Response
from app.config import settings
from app import observability as obs
from app.services import limits, moot_store
from app.boundary import Failure
from app.models.schemas import Case, CaseCreate
from app.services import case_service

router = APIRouter()

@router.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint required by Phase 1 specification."""
    return {"status": "ok"}

@router.post("/api/cases", response_model=Case, tags=["Cases"])
async def create_case(case_data: CaseCreate, request: Request, response: Response):
    limits.limit(limits.client(request), "register", settings.REGISTER_PER_MINUTE)
    record, token = case_service.register(case_data)
    response.headers["X-Case-Token"] = token
    response.headers["X-Case-Expires"] = record.expires.isoformat()
    obs.emit("case_registered", case_id=obs.identity(record.case.case_id))
    return record.case


def owned(request, case_id):
    limits.limit(limits.client(request), "read", settings.READ_PER_MINUTE)
    return case_service.authorize(case_id, request.headers.get("x-case-token", ""))


@router.get("/api/cases/{case_id}", response_model=Case, tags=["Cases"])
def get_case(case_id: str, request: Request):
    return owned(request, case_id).case


@router.get("/api/cases/{case_id}/status", tags=["Cases"])
def status(case_id: str, request: Request):
    record = owned(request, case_id)
    return {"status": record.status, "trial_id": record.trial_id}


@router.delete("/api/cases/{case_id}", status_code=204, tags=["Cases"])
def delete_case(case_id: str, request: Request):
    with case_service.lock:
        if owned(request, case_id).status == "running":
            raise Failure(409, "TRIAL_IN_PROGRESS", "Wait for the active trial to finish.")
        from app.observability.storage import forget
        try:
            forget(obs.identity(case_id))
        except Exception:
            raise Failure(503, "DELETE_UNAVAILABLE", "Could not clear operational records. Retry later.") from None
        moot_store.delete_case(case_id)
        obs.emit("case_deleted")
        del case_service._cases_db[case_id]
