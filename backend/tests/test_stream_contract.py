import json

from fastapi.testclient import TestClient
import pytest

from app.graph import debate_graph
from app.main import app
from app.services import case_service
from app.services.llm import ProviderLimitError, ProviderUnavailable


@pytest.fixture
def trial(monkeypatch):
    monkeypatch.setattr(case_service, "_cases_db", {})
    with TestClient(app) as client:
        registration = client.post("/api/cases", json=dict(title="Record", facts="Public facts",
            legal_question="Which issue?", jurisdiction="India", applicable_laws=[]))
        client.headers["X-Case-Token"] = registration.headers["X-Case-Token"]
        record = registration.json()

        def fetch(rounds):
            url = "/api/debate/stream/" + record["case_id"]
            response = client.get(url, params={"max_rounds": rounds})
            assert response.headers["content-type"].startswith("text/event-stream")
            assert "sentinel" not in response.text
            return [json.loads(line[6:]) for line in response.text.splitlines() if line]
        yield fetch


@pytest.mark.parametrize("limit", [1, 2, 3, 6])
def test_every_configured_round_and_exactly_one_verdict(trial, monkeypatch, limit):
    def speaker(side):
        def call(data):
            n = data["round_number"]
            if n > 1:
                assert data["judge_questions"] == [f"Question {n-1}"]
            return {side + "_argument": f"Point {n}", "draft": "sentinel"}
        return call

    monkeypatch.setattr(debate_graph, "prosecution_node", speaker("prosecution"))
    monkeypatch.setattr(debate_graph, "defence_node", speaker("defence"))
    monkeypatch.setattr(debate_graph, "judge_node", lambda data: {
        "judge_questions": [f"Question {data['round_number']}"], "private": "sentinel"})
    monkeypatch.setattr(debate_graph, "final_verdict_node", lambda data: {
        "final_verdict_details": {"round": data["round_number"]}, "draft": "sentinel"})
    events = trial(limit)
    expected = ["case_started"]
    for n in range(1, limit+1):
        if n > 1:
            expected.append("round_started")
        expected.extend(["prosecution_completed", "defence_completed", "judge_completed"])
    assert [e["event"] for e in events] == expected + ["final_verdict_completed", "debate_completed"]
    assert events[-2]["data"]["final_verdict_details"]["round"] == limit


@pytest.mark.parametrize("failure", [ProviderLimitError, ProviderUnavailable, RuntimeError])
def test_stream_failure_is_terminal_and_redacted(trial, monkeypatch, failure):
    def fail(data):
        raise failure("private sentinel")
    monkeypatch.setattr(debate_graph, "prosecution_node", fail)
    assert [e["event"] for e in trial(3)] == ["case_started", "error"]
