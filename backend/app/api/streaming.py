import json
from typing import Annotated
from fastapi import APIRouter, Query
from fastapi.encoders import jsonable_encoder
from app.rag.citations import CitationError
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
    
    graph = create_debate_graph()
    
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
    try:
        async for event in graph.astream_events(initial_state, version="v2"):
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
            yield f"data: {json.dumps(jsonable_encoder(payload))}\n\n"
        yield f"data: {json.dumps({'event': 'debate_completed'})}\n\n"
    except Exception as exc:
        message = ("Turn rejected because a citation could not be verified."
                   if isinstance(exc, CitationError) else "The debate could not complete this turn.")
        if isinstance(exc, ProviderLimitError):
            message = "The model provider reached its request or token limit. Retry after the limit resets."
        elif isinstance(exc, ProviderUnavailable):
            message = "Model request failed. Check the provider configuration and connection, then retry."
        elif isinstance(exc, UnsupportedClaim):
            message = "Turn withheld because the evidence did not support a claim or citation."
        elif isinstance(exc, ReviewUnavailable):
            message = "Turn withheld because the evidence review could not be completed."
        yield f"data: {json.dumps({'event': 'error', 'message': message})}\n\n"

@router.get("/api/debate/stream/{case_id}", tags=["Debate"])
async def stream_debate(case_id: str, max_rounds: Annotated[int, Query(ge=1, le=6)] = 3):
    return StreamingResponse(debate_event_generator(case_id, max_rounds), media_type="text/event-stream")
