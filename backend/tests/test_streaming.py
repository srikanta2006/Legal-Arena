import pytest
from fastapi.testclient import TestClient
from unittest.mock import patch, MagicMock, AsyncMock
import json
from app.main import app

client = TestClient(app)

@pytest.fixture
def mock_case():
    case = MagicMock()
    case.facts = "Mock facts"
    case.legal_question = "Mock question"
    return case

@patch("app.api.streaming.get_case")
@patch("app.api.streaming.create_debate_graph")
def test_stream_debate_not_found(mock_create_graph, mock_get_case):
    mock_get_case.return_value = None
    response = client.get("/api/debate/stream/invalid_id")
    assert response.status_code == 404
    
@patch("app.api.streaming.get_case")
@patch("app.api.streaming.create_debate_graph")
def test_stream_debate_success(mock_create_graph, mock_get_case, mock_case):
    mock_get_case.return_value = mock_case
    
    mock_graph = MagicMock()
    
    # We must mock the async generator astream_events
    async def mock_astream_events(*args, **kwargs):
        # Mock token stream
        yield {
            "event": "on_chat_model_stream",
            "metadata": {"langgraph_node": "prosecution"},
            "data": {
                "chunk": MagicMock(additional_kwargs={"tool_calls": [{"function": {"arguments": "Mock token"}}]})
            }
        }
        # Mock node completion
        yield {
            "event": "on_chain_end",
            "name": "prosecution",
            "data": {"output": {"prosecution_argument": "arg 1", "prosecution_memory": "private"}}
        }
        yield {
            "event": "on_chain_end",
            "name": "increment_round",
            "data": {"output": {"round_number": 2}}
        }
        yield {
            "event": "on_chain_end",
            "name": "judge",
            "data": {"output": {"judge_observations": "obs 1"}}
        }
    
        yield {"event": "on_chain_end", "name": "final_verdict",
               "data": {"output": {"final_verdict_details": {"verdict": "Test"}}}}

    mock_graph.astream_events = mock_astream_events
    mock_create_graph.return_value = mock_graph
    
    created = client.post("/api/cases", json=dict(title="Test", facts="Record", legal_question="Issue",
                                                  jurisdiction="India", applicable_laws=[]))
    response = client.get("/api/debate/stream/" + created.json()["case_id"],
                          headers={"X-Case-Token": created.headers["X-Case-Token"]})
    
    assert response.status_code == 200
    text = response.text
    assert "Mock token" not in text and "private" not in text
    assert "case_started" in text
    assert "prosecution_completed" in text
    assert "round_started" in text
    assert "judge_completed" in text
    assert "debate_completed" in text


@patch("app.api.streaming.get_case")
@patch("app.api.streaming.create_debate_graph")
def test_rejected_draft_never_published(mock_graph, get_case, mock_case):
    from app.rag.citations import CitationError

    get_case.return_value = mock_case

    async def events(*args, **kwargs):
        yield {"event": "on_chat_model_stream", "data": {"chunk": MagicMock(content="unverified draft")}}
        raise CitationError()

    mock_graph.return_value.astream_events = events
    created = client.post("/api/cases", json=dict(title="Test", facts="Record", legal_question="Issue",
                                                  jurisdiction="India", applicable_laws=[]))
    response = client.get("/api/debate/stream/" + created.json()["case_id"],
                          headers={"X-Case-Token": created.headers["X-Case-Token"]})
    assert "unverified draft" not in response.text
    assert "citation could not be verified" in response.text
    assert "debate_completed" not in response.text
