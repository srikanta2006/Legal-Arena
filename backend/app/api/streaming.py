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
    # Use astream_events for token-by-token streaming
    try:
        async for event in graph.astream_events(initial_state, version="v2"):
            kind = event["event"]
            
            if kind == "on_chat_model_stream":
                chunk = event["data"]["chunk"]
                token = ""
                # 1. Direct content stream (Groq, Anthropic, Ollama)
                if isinstance(getattr(chunk, "content", None), str) and chunk.content:
                    token = chunk.content
                # 2. OpenAI structured tool call arguments
                elif isinstance(getattr(chunk, "additional_kwargs", None), dict) and "tool_calls" in chunk.additional_kwargs and chunk.additional_kwargs["tool_calls"]:
                    tool_call_chunk = chunk.additional_kwargs["tool_calls"][0]
                    if isinstance(tool_call_chunk, dict) and "function" in tool_call_chunk and "arguments" in tool_call_chunk["function"]:
                        token = str(tool_call_chunk["function"]["arguments"])
                # 3. Standard tool_call_chunks
                elif getattr(chunk, "tool_call_chunks", None) and isinstance(chunk.tool_call_chunks, list):
                    token = str(chunk.tool_call_chunks[0].get("args", ""))

                if token:
                    node_name = event.get("metadata", {}).get("langgraph_node", "unknown")
                    # Yield the raw token to the frontend
                    yield f"data: {json.dumps({'event': 'token', 'node': node_name, 'data': token})}\n\n"
                            
            elif kind == "on_chain_end":
                # Check if this is a node completion event
                if event.get("name") in ["prosecution", "defence", "judge", "final_verdict", "increment_round"]:
                    node = event["name"]
                    state_update = event["data"].get("output", {})
                    
                    # Filter out null or missing outputs
                    if not state_update or not isinstance(state_update, dict):
                        continue
                    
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
    except Exception as e:
        error_msg = str(e)
        if "insufficient_quota" in error_msg:
            error_msg = "OpenAI API Error: You have no credits remaining. Please check your API billing."
        yield f"data: {json.dumps({'event': 'error', 'message': error_msg})}\n\n"

@router.get("/api/debate/stream/{case_id}", tags=["Debate"])
async def stream_debate(case_id: str, max_rounds: int = 3):
    return StreamingResponse(debate_event_generator(case_id, max_rounds), media_type="text/event-stream")
