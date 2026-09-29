from fastapi import APIRouter

router = APIRouter()

@router.get("/health", tags=["Health"])
async def health_check():
    """Health check endpoint required by Phase 1 specification."""
    return {"status": "ok"}
