import json
from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from app.services.case_service import get_case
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
        "round_number": 1,
        "max_rounds": max_rounds,
        "judge_questions": [],
        "required_clarifications": [],
        "debate_history": []
    }
    
    # Use astream for non-blocking execution in FastAPI
    async for output in graph.astream(initial_state, stream_mode="updates"):
        for node, state_update in output.items():
            if node == "increment_round":
                yield f"data: {json.dumps({'event': 'round_started', 'round_number': state_update.get('round_number', 0)})}\n\n"
                continue
                
            event_type = f"{node}_completed"
            
            safe_update = {}
            for k, v in state_update.items():
                if hasattr(v, "model_dump"):
                    safe_update[k] = v.model_dump()
                elif isinstance(v, list):
                    safe_update[k] = [i.model_dump() if hasattr(i, "model_dump") else i for i in v]
                else:
                    safe_update[k] = v
            yield f"data: {json.dumps({'event': event_type, 'node': node, 'data': safe_update})}\n\n"
            
    yield f"data: {json.dumps({'event': 'debate_completed'})}\n\n"

@router.get("/api/debate/stream/{case_id}", tags=["Debate"])
async def stream_debate(case_id: str, max_rounds: int = 3):
    return StreamingResponse(debate_event_generator(case_id, max_rounds), media_type="text/event-stream")
