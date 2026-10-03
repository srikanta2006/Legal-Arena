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
    assert response.status_code == 200
    assert '"event": "error"' in response.text
    
@patch("app.api.streaming.get_case")
@patch("app.api.streaming.create_debate_graph")
def test_stream_debate_success(mock_create_graph, mock_get_case, mock_case):
    mock_get_case.return_value = mock_case
    
    mock_graph = MagicMock()
    
    # We must mock the async generator astream
    async def mock_astream(*args, **kwargs):
        yield {"prosecution": {"prosecution_argument": "arg 1"}}
        yield {"increment_round": {"round_number": 2}}
        yield {"judge": {"judge_observations": "obs 1"}}
    
    mock_graph.astream = mock_astream
    mock_create_graph.return_value = mock_graph
    
    response = client.get("/api/debate/stream/valid_id")
    
    assert response.status_code == 200
    text = response.text
    assert "case_started" in text
    assert "prosecution_completed" in text
    assert "round_started" in text
    assert "judge_completed" in text
    assert "debate_completed" in text
