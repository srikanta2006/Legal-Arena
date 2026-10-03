from fastapi import APIRouter, HTTPException
from app.models.schemas import Case, CaseCreate
from app.services import case_service

router = APIRouter()

@router.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint required by Phase 1 specification."""
    return {"status": "ok"}

@router.post("/api/cases", response_model=Case, tags=["Cases"])
async def create_case(case_data: CaseCreate):
    """Create a new case."""
    return case_service.create_case(case_data)

@router.get("/api/cases/{case_id}", response_model=Case, tags=["Cases"])
async def get_case(case_id: str):
    """Retrieve a case by ID."""
    case = case_service.get_case(case_id)
    if not case:
        raise HTTPException(status_code=404, detail="Case not found")
    return case
