from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.routes import router as api_router
from app.api.streaming import router as streaming_router
from app.api.moot import router as moot_router
from app.api.evaluations import router as evaluation_router

app = FastAPI(
    title=settings.PROJECT_NAME,
    description="LegalArena - Adversarial Multi-Agent Legal Reasoning System",
    version="0.1.0"
)

# CORS middleware for Next.js frontend communication
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.include_router(streaming_router)
app.include_router(moot_router)
app.include_router(evaluation_router)

@app.get("/health", tags=["Health"])
async def root_health():
    """Health check endpoint returning status ok."""
    return {"status": "ok"}
