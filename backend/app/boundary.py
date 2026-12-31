"""Public transport policy. Never log request bodies, credentials or exception text."""
import logging
from uuid import uuid4

from fastapi import HTTPException
from fastapi.responses import JSONResponse
from app.config import settings

log = logging.getLogger("legalarena")
log.setLevel(logging.INFO)
if not log.handlers:
    log.addHandler(logging.StreamHandler())
CODES = {400: "INVALID_REQUEST", 403: "ACCESS_DENIED", 404: "NOT_FOUND",
         405: "METHOD_NOT_ALLOWED", 409: "TRIAL_IN_PROGRESS", 410: "SESSION_EXPIRED",
         413: "REQUEST_TOO_LARGE", 422: "INVALID_REQUEST", 429: "RATE_LIMITED",
         500: "INTERNAL_ERROR", 503: "PROVIDER_UNAVAILABLE", 504: "TRIAL_TIMEOUT"}


class Failure(HTTPException):
    def __init__(self, status, code, message, headers=None):
        super().__init__(status, message, headers)
        self.code = code


def failure(request, status, message, code=None, headers=None):
    code = code or CODES.get(status, "REQUEST_FAILED")
    rid = request.state.request_id
    log.info("request_failed request=%s status=%d code=%s", rid, status, code)
    return JSONResponse({"detail": message, "error": {
        "code": code, "message": message, "request_id": rid,
        "retryable": status in (429, 503, 504) and code != "PROVIDER_QUOTA_EXHAUSTED",
    }}, status_code=status, headers=headers)


async def invalid(request, exc):
    return failure(request, 422, "Check the required fields and input limits.")


async def rejected(request, exc):
    # Only application-controlled HTTP errors contain client-facing text.
    message = exc.detail if isinstance(exc, HTTPException) else "Request rejected."
    return failure(request, exc.status_code, message, getattr(exc, "code", None), exc.headers)


async def boundary(request, call_next):
    request.state.request_id = uuid4().hex
    try:
        length = request.headers.get("content-length", "0")
        if not length.isdecimal() or len(length) > 12:
            raise HTTPException(400, "Invalid content length.")
        limit = settings.MAX_REQUEST_BYTES
        if int(length) > limit:
            raise HTTPException(413, "Request is too large.")
        body = bytearray()
        async for chunk in request.stream():
            if len(body) + len(chunk) > limit:
                raise HTTPException(413, "Request is too large.")
            body.extend(chunk)
        # Starlette's cached request replays these bounded bytes for validation.
        request._body = bytes(body)
        if request.url.path == "/api/evaluations":
            from app.services import limits
            limits.limit(limits.client(request), "reports", settings.REPORTS_PER_MINUTE)
        response = await call_next(request)
    except HTTPException as exc:
        response = await rejected(request, exc)
    except Exception:
        response = failure(request, 500, "Could not complete this request.")
    response.headers["X-Request-ID"] = request.state.request_id
    response.headers["Cache-Control"] = "no-store"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    return response
