from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config import settings
from app.api.observability import router as monitor_router
from app.api.routes import router as api_router
from app.api.streaming import router as streaming_router
from app.api.moot import router as moot_router
from app.api.evaluations import router as evaluation_router

from fastapi.exceptions import RequestValidationError
from starlette.exceptions import HTTPException
from app.boundary import boundary, invalid, rejected

import asyncio
from contextlib import asynccontextmanager, suppress
from app.services import case_service, moot_store
from app.boundary import log
from app.observability.storage import writer


async def cleanup():
    while True:
        await asyncio.sleep(300)
        try:
            await asyncio.to_thread(case_service.purge)
            await asyncio.to_thread(moot_store.purge)
        except Exception:
            log.warning("retention_cleanup_failed")


@asynccontextmanager
async def lifespan(app):
    if settings.ENVIRONMENT == "production":
        from app.deploy import check_storage, verify_index
        await asyncio.to_thread(check_storage)
        await asyncio.to_thread(verify_index)
        app.state.index_verified = True
    task = asyncio.create_task(cleanup())
    try:
        with writer():
            yield
    finally:
        app.state.index_verified = False
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


app = FastAPI(
    lifespan=lifespan,
    openapi_url=None if settings.ENVIRONMENT == "production" else "/openapi.json",
    title=settings.PROJECT_NAME,
    description="LegalArena - Adversarial Multi-Agent Legal Reasoning System",
    version="0.1.0"
)

app.add_exception_handler(RequestValidationError, invalid)
app.add_exception_handler(HTTPException, rejected)
app.middleware("http")(boundary)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.origins,
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "X-Case-ID", "Content-Type", "X-Case-Token", "X-Moot-Session"],
    expose_headers=["X-Case-Token", "X-Case-Expires", "X-Request-ID", "Retry-After", "X-Trial-ID"],
)

app.include_router(api_router)
app.include_router(monitor_router)
app.include_router(streaming_router)
app.include_router(moot_router)
app.include_router(evaluation_router)


@app.get("/health/live")
def live():
    return {"status": "ok"}


@app.get("/health/ready")
def ready():
    from fastapi.responses import JSONResponse
    from app.deploy import check_storage
    from app.rag.vectorstore import get_vectorstore
    try:
        if settings.ENVIRONMENT == "production" and not getattr(app.state, "index_verified", False):
            raise RuntimeError()
        check_storage()
        if not get_vectorstore().get(limit=1)["ids"]:
            raise RuntimeError()
    except Exception:
        return JSONResponse({"status": "unavailable"}, status_code=503)
    return {"status": "ready"}

@app.get("/health", tags=["Health"])
async def root_health():
    """Health check endpoint returning status ok."""
    return {"status": "ok"}
