"""Closed operational schema. No payloads, free-form messages or exception text."""
from contextlib import contextmanager
from contextvars import ContextVar
from functools import wraps
from datetime import datetime, timezone
from hashlib import sha256
from time import perf_counter
from typing import Annotated, Literal
from uuid import uuid4
import logging

from pydantic import BaseModel, ConfigDict, Field, NonNegativeInt, field_validator
from app.config import settings

log = logging.getLogger("legalarena")
current = ContextVar("operation", default={})
sink = None
dropped = 0
ID = Annotated[str, Field(pattern=r"^[0-9a-f]{32}$")]


def identity(value):
    return sha256(str(value).encode()).hexdigest()[:32]


class Event(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True, allow_inf_nan=False)
    schema_version: Literal[1] = 1
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    event: Literal["request", "case_registered", "case_deleted", "trial_started", "trial_finished",
                   "round_started", "round_completed", "agent", "verdict", "retrieval", "model",
                   "retry", "correction", "verification", "submission", "assistance", "resume",
                   "benchmark_started", "benchmark_finished", "abstention", "rejection"]
    status: Literal["started", "completed", "failed", "cancelled", "timed_out", "abstained"] = "completed"
    request_id: ID | None = None
    case_id: ID | None = None
    debate_id: ID | None = None
    operation_id: ID = Field(default_factory=lambda: uuid4().hex)
    parent_operation_id: ID | None = None
    campaign_id: ID | None = None
    mode: Literal["simulation", "moot", "evaluation"] | None = None
    level: Literal["guided", "assisted", "expert"] | None = None
    round: int | None = Field(None, ge=1, le=6)
    agent: Literal["prosecution", "defence", "judge", "coach"] | None = None
    provider: Literal["ollama", "groq", "openai"] | None = None
    model: str | None = Field(None, pattern=r"^[a-zA-Z0-9._:/-]{1,96}$")
    latency_ms: float | None = Field(None, ge=0)
    http_status: int | None = Field(None, ge=100, le=599)
    error_code: Literal["timeout", "provider", "quota", "index", "claim", "citation", "invalid",
                        "denied", "limited", "conflict", "unavailable", "internal", "verification",
                        "privacy", "incomplete", "repetition"] | None = None
    attempt: NonNegativeInt | None = None
    input_tokens: NonNegativeInt | None = None
    output_tokens: NonNegativeInt | None = None
    total_tokens: NonNegativeInt | None = None
    retrieval_count: NonNegativeInt | None = None
    chunks: NonNegativeInt | None = None
    dense: NonNegativeInt | None = None
    sparse: NonNegativeInt | None = None
    temporal: bool | None = None
    legislation: bool | None = None
    check: Literal["premise", "application", "claim"] | None = None
    purpose: Literal["verification", "assistance", "verdict", "argument", "judging"] | None = None


    @field_validator("model")
    @classmethod
    def model_label(cls, value):
        if value and (value.startswith(("sk-", "gsk_", "ghp_")) or value in (
                settings.OPENAI_API_KEY, settings.GROQ_API_KEY, settings.OBSERVABILITY_OPERATOR_TOKEN)):
            raise ValueError("Credential in model field")
        return value


def emit(event, **fields):
    global dropped
    if not settings.OBSERVABILITY_ENABLED:
        return
    try:
        context = current.get()
        if "operation_id" not in fields and "operation_id" in context:
            fields.update(operation_id=uuid4().hex, parent_operation_id=context["operation_id"])
        item = Event(event=event, **(context | fields))
        log.info(item.model_dump_json(exclude_none=True))
        if sink:
            sink(item)
    except Exception:
        dropped += 1
        if dropped == 1:
            log.warning('{"event":"telemetry_degraded"}')


@contextmanager
def scope(**fields):
    token = current.set(current.get() | fields)
    try:
        yield
    finally:
        current.reset(token)


def error(exc):
    return {"TimeoutError":"timeout", "ProviderLimitError":"quota", "RateLimitError":"quota",
            "ProviderUnavailable":"provider", "UnsupportedClaim":"claim", "CitationError":"citation",
            "ReviewUnavailable":"verification", "RetrievalUnavailable":"index", "PrivacyError":"privacy",
            "InvalidArgument":"invalid", "ValidationError":"invalid"}.get(type(exc).__name__, "internal")


def elapsed(start):
    return round((perf_counter() - start) * 1000, 3)


@contextmanager
def span(event, **fields):
    parent = current.get().get("operation_id")
    start = perf_counter()
    details = {}
    with scope(operation_id=uuid4().hex, parent_operation_id=parent, **fields):
        try:
            yield details
        except BaseException as exc:
            details.update(status="failed", error_code=error(exc))
            raise
        finally:
            emit(event, operation_id=current.get()["operation_id"], latency_ms=elapsed(start), **details)


def measure(event, **fields):
    def decorate(fn):
        @wraps(fn)
        def measured(*args, **kwargs):
            with span(event, **fields):
                return fn(*args, **kwargs)
        return measured
    return decorate


def check(kind):
    """Observe Boolean verification outcomes without changing the decision."""
    def decorate(fn):
        @wraps(fn)
        def checked(*args, **kwargs):
            with span("verification", purpose="verification", check=kind) as details:
                ok = fn(*args, **kwargs)
                if not ok:
                    details.update(status="failed", error_code="verification")
                return ok
        return checked
    return decorate


def turn(role, fn, final=False):
    @wraps(fn)
    def run(state):
        number = state.get("round_number", 1)
        with scope(round=number, agent=role):
            if role == "prosecution":
                emit("round_started", status="started")
            purpose = "verdict" if final else "judging" if role == "judge" else "argument"
            with span("verdict" if final else "agent", purpose=purpose):
                result = fn(state)
            if final:
                from app.services.evaluation_trial import ABSTENTIONS
                verdict = result.get("final_verdict_details")
                if getattr(verdict, "verdict", "") in ABSTENTIONS:
                    emit("abstention")
            elif role == "judge":
                emit("round_completed")
            return result
    return run
