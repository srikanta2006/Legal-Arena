import asyncio
from time import monotonic
from uuid import uuid4
from app.boundary import Failure
from app import observability as obs
from app.services import case_service
from app.services.llm import deadline
import json
from typing import Annotated
from fastapi import APIRouter, Query, Request
from app.api.routes import owned
from app.config import settings
from app.services import limits
from fastapi.encoders import jsonable_encoder
from app.rag.citations import CitationError
from app.rag.retriever import RetrievalUnavailable
from app.rag.claims import UnsupportedClaim, ReviewUnavailable
from fastapi.responses import StreamingResponse
from app.services.case_service import get_case
from app.services.llm import ProviderLimitError, ProviderUnavailable
from app.graph.debate_graph import create_debate_graph

router = APIRouter()

async def debate_event_generator(case_id: str, max_rounds: int = 3):
    case = get_case(case_id)
    if not case:
        yield f"data: {json.dumps({'event': 'error', 'message': 'Case not found'})}\n\n"
        return
        
    yield f"data: {json.dumps({'event': 'case_started', 'case_id': case_id})}\n\n"

    initial_state = {
        "case_facts": case.facts,
        "legal_question": case.legal_question,
        "applicable_laws": case.applicable_laws,
        "round_number": 1,
        "max_rounds": max_rounds,
    }
    
    # Publish only committed node updates. Provider tokens contain unverified drafts.
    public = {
        "prosecution": ("prosecution_argument", "prosecution_sources"),
        "defence": ("defence_argument", "defence_sources"),
        "judge": ("judge_observations", "judge_scores", "judge_questions", "required_clarifications"),
        "final_verdict": ("final_verdict_details",),
    }
    verdict = None
    try:
        graph = create_debate_graph()
        events = aiter(graph.astream_events(initial_state, version="v2"))
        end = deadline.get() or monotonic() + settings.TRIAL_TIMEOUT_SECONDS
        while True:
            try:
                event = await asyncio.wait_for(anext(events), timeout=end - monotonic())
            except StopAsyncIteration:
                break
            if event["event"] != "on_chain_end":
                continue
            node = event.get("name")
            update = event["data"].get("output")
            if not isinstance(update, dict):
                continue
            if node == "increment_round":
                payload = {"event": "round_started", "round_number": update["round_number"]}
            elif node in public:
                data = {k: update[k] for k in public[node] if k in update}
                if node == "judge" and update.get("debate_history"):
                    issue = getattr(update["debate_history"][-1], "issue_record", None)
                    if issue:
                        data["issue_record"] = issue.model_dump()
                payload = {"event": f"{node}_completed", "node": node, "data": data}
            else:
                continue
            if node == "final_verdict":
                if verdict or not data.get("final_verdict_details"):
                    raise ValueError("Invalid verdict")
                verdict = payload
                continue
            yield f"data: {json.dumps(jsonable_encoder(payload))}\n\n"
        if not verdict:
            raise ValueError("Missing verdict")
        yield f"data: {json.dumps(jsonable_encoder(verdict))}\n\n"
        yield f"data: {json.dumps({'event': 'debate_completed'})}\n\n"
    except Exception as exc:
        message = ("Turn rejected because a citation could not be verified."
                   if isinstance(exc, CitationError) else "The debate could not complete this turn.")
        code = "CITATION_REJECTED" if isinstance(exc, CitationError) else "TRIAL_FAILED"
        if isinstance(exc, TimeoutError):
            code = "TRIAL_TIMEOUT"
            message = "Trial timed out. Start a new simulation to retry."
        elif isinstance(exc, RetrievalUnavailable):
            code = "RETRIEVAL_UNAVAILABLE"
            message = "The legal index is unavailable. Retry later."
        elif isinstance(exc, ProviderLimitError):
            code = "PROVIDER_QUOTA_EXHAUSTED"
            message = "The model provider reached its request or token limit. Retry after the limit resets."
        elif isinstance(exc, ProviderUnavailable):
            code = "PROVIDER_UNAVAILABLE"
            message = "Model request failed. Check the provider configuration and connection, then retry."
        elif isinstance(exc, UnsupportedClaim):
            code = "UNSUPPORTED_CLAIM"
            message = "Turn withheld because the evidence did not support a claim or citation."
        elif isinstance(exc, ReviewUnavailable):
            code = "REVIEW_UNAVAILABLE"
            message = "Turn withheld because the evidence review could not be completed."
        yield f"data: {json.dumps({'event': 'error', 'message': message, 'code': code})}\n\n"

async def heartbeats(frames, interval=15):
    """SSE comments keep idle connections active without exposing graph events."""
    from contextlib import aclosing, suppress
    async with aclosing(frames):
        while True:
            pending = asyncio.create_task(anext(frames))
            try:
                while not (await asyncio.wait({pending}, timeout=interval))[0]:
                    yield ": keep-alive\n\n"
                frame = pending.result()
            except StopAsyncIteration:
                return
            finally:
                if not pending.done():
                    pending.cancel()
                with suppress(asyncio.CancelledError, StopAsyncIteration):
                    await pending
            yield frame


class TrialStream(StreamingResponse):
    """Hold the reservation through response delivery, including cancellation."""
    def __init__(self, record, identity, rounds, rerun, request_id):
        self.record = record
        self.identity = identity
        self.rounds = rounds
        self.rerun = rerun
        self.request_id = request_id
        super().__init__(heartbeats(self.events()), media_type="text/event-stream",
                         headers={"Cache-Control": "no-store, no-transform", "X-Accel-Buffering": "no"})

    async def events(self):
        async for frame in debate_event_generator(self.record.case.case_id, self.rounds):
            event = json.loads(frame[6:])
            if event["event"] == "error":
                self.failure = {"TRIAL_TIMEOUT":"timeout", "RETRIEVAL_UNAVAILABLE":"index",
                                "PROVIDER_QUOTA_EXHAUSTED":"quota", "PROVIDER_UNAVAILABLE":"provider",
                                "UNSUPPORTED_CLAIM":"claim", "CITATION_REJECTED":"citation",
                                "REVIEW_UNAVAILABLE":"verification"}.get(event.get("code"), "internal")
                self.result = "timed_out" if event.get("code") == "TRIAL_TIMEOUT" else "failed"
                event["request_id"] = self.request_id
                event["retryable"] = event.get("code") in {"PROVIDER_UNAVAILABLE", "TRIAL_TIMEOUT", "REVIEW_UNAVAILABLE", "RETRIEVAL_UNAVAILABLE"}
                frame = "data: " + json.dumps(event) + "\n\n"
            elif event["event"] == "debate_completed":
                self.result = "completed"
            yield frame

    async def __call__(self, scope, receive, send):
        with limits.slot(self.identity):
            record = self.record
            with case_service.lock:
                if case_service.get_case(record.case.case_id) is None:
                    raise Failure(404, "CASE_NOT_FOUND", "Case not found.")
                if record.status == "running":
                    raise Failure(409, "TRIAL_IN_PROGRESS", "Trial already running.")
                if record.status != "registered" and not self.rerun:
                    raise Failure(409, "REPLAY_BLOCKED", "Start a new simulation to retry.")
                limits.limit(self.identity, "start", settings.TRIALS_PER_TEN_MINUTES, 600)
                record.status = "running"
                record.trial_id = uuid4().hex
                self.headers["X-Trial-ID"] = record.trial_id
            self.result = "cancelled"
            token = deadline.set(monotonic() + settings.TRIAL_TIMEOUT_SECONDS)
            self.failure = None
            with obs.scope(debate_id=record.trial_id, case_id=obs.identity(record.case.case_id),
                           mode="simulation", provider=settings.LLM_PROVIDER):
                obs.emit("trial_started", status="started")
                start = obs.perf_counter()
                try:
                    await super().__call__(scope, receive, send)
                finally:
                    deadline.reset(token)
                    with case_service.lock:
                        record.status = self.result
                    obs.emit("trial_finished", status=self.result, latency_ms=obs.elapsed(start),
                             error_code=self.failure)


@router.get("/api/debate/stream/{case_id}", tags=["Debate"])
async def stream_debate(case_id: str, request: Request,
                        max_rounds: Annotated[int, Query(ge=1, le=6)] = 3, rerun: bool = False):
    return TrialStream(owned(request, case_id), limits.client(request), max_rounds, rerun,
                       request.state.request_id)
