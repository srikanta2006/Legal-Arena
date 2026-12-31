from fastapi.testclient import TestClient
import pytest
from app.config import Settings, settings
from app.main import app


def test_production_policy():
    params = dict(_env_file=None, ENVIRONMENT="production", LLM_PROVIDER="ollama",
                  EMBEDDING_PROVIDER="chroma_default", LLM_BASE_URL=None,
                  OPENAI_API_KEY=None, GROQ_API_KEY=None, ALLOWED_ORIGINS="https://court.example")
    for bad in ({"ALLOWED_ORIGINS": "*"}, {"LLM_PROVIDER": "groq"},
                {"RATE_LIMIT_ENABLED": False}, {"LLM_BASE_URL": "https://example.org"}):
        with pytest.raises(ValueError):
            Settings(**(params | bad))
    config = Settings(**params)
    config.OPENAI_API_KEY = "private sentinel"
    assert "sentinel" not in repr(config) + config.model_dump_json()


def test_request_boundary(monkeypatch):
    client = TestClient(app)
    headers = {"Origin": "https://untrusted.invalid", "Access-Control-Request-Method": "POST"}
    assert client.options("/api/cases", headers=headers).status_code == 400
    headers["Origin"] = settings.origins[0]
    assert client.options("/api/cases", headers=headers).status_code == 200
    r = client.post("/api/cases", json={"title": "private sentinel"})
    assert r.status_code == 422 and "sentinel" not in r.text
    assert r.headers["x-request-id"] == r.json()["error"]["request_id"]
    monkeypatch.setattr(settings, "MAX_REQUEST_BYTES", 5)
    for data in (b"123456", iter([b"123", b"456"])):
        assert client.post("/api/cases", content=data).status_code == 413


CASE = dict(title="Test", facts="Private facts", legal_question="Question", jurisdiction="India",
            applicable_laws=[])


def test_case_ownership_and_retention(monkeypatch, tmp_path):
    from app.services import case_service
    from datetime import timedelta
    monkeypatch.setattr(settings, "MOOT_DB", str(tmp_path / "checkpoints.db"))
    client = TestClient(app)
    a, b = [client.post("/api/cases", json=CASE) for _ in range(2)]
    key = "X-Case-Token"
    case_id = a.json()["case_id"]
    path = "/api/cases/" + case_id
    assert a.headers[key] not in a.text
    for headers in ({}, {key: b.headers[key]}):
        for route in [path, path+"/status", "/api/debate/stream/"+case_id]:
            assert client.get(route, headers=headers).status_code == 404
        assert client.post("/api/moot", json={"case_id":case_id, "side":"defence"}, headers=headers).status_code == 404
        assert client.delete(path, headers=headers).status_code == 404
    headers = {key: a.headers[key]}
    assert client.get(path, headers=headers).json() == a.json()
    assert client.delete(path, headers=headers).status_code == 204
    assert client.get(path, headers=headers).status_code == 404
    case_id = b.json()["case_id"]
    case_service._cases_db[case_id].expires -= timedelta(days=2)
    assert client.get("/api/cases/"+case_id, headers={key:b.headers[key]}).status_code == 410


def test_limit_and_release(monkeypatch):
    from app.services import limits
    from app.boundary import Failure
    monkeypatch.setattr(settings, "RATE_LIMIT_ENABLED", True)
    monkeypatch.setattr(settings, "REGISTER_PER_MINUTE", 1)
    monkeypatch.setattr(settings, "MAX_CONCURRENT_TRIALS", 1)
    client = TestClient(app)
    assert client.post("/api/cases", json=CASE).status_code == 200
    blocked = client.post("/api/cases", json=CASE)
    assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0
    with limits.slot("a"):
        for identity, status in [("a",409), ("b",429)]:
            with pytest.raises(Failure) as exc:
                with limits.slot(identity):
                    pytest.fail("duplicate admission")
            assert exc.value.status_code == status
    with limits.slot("b"):
        assert "b" in limits._active


@pytest.mark.parametrize("cause,status", [("timeout","timed_out"),("missing","failed"),
                                          ("success","completed"),("setup","failed")])
def test_lifecycle_and_logs(monkeypatch, caplog, cause, status):
    import asyncio
    from app.api import streaming
    from app.services import limits
    from types import SimpleNamespace

    async def events(*args, **kwargs):
        if cause == "timeout":
            await asyncio.sleep(1)
        if cause == "success":
            yield dict(event="on_chain_end", name="final_verdict",
                       data={"output":{"final_verdict_details":{"verdict":"Finding"}}})

    def graph():
        if cause == "setup":
            raise RuntimeError("private sentinel")
        return SimpleNamespace(astream_events=events)

    caplog.set_level("INFO", logger="legalarena")
    monkeypatch.setattr(streaming, "create_debate_graph", graph)
    if cause == "timeout":
        monkeypatch.setattr(settings, "TRIAL_TIMEOUT_SECONDS", .05)
    client = TestClient(app)
    reg = client.post("/api/cases", json=CASE)
    key = reg.headers["x-case-token"]
    client.headers["X-Case-Token"] = key
    case = reg.json()["case_id"]
    path = "/api/debate/stream/"+case
    with limits.slot("testclient"):
        assert client.get(path).status_code == 409
    response = client.get(path)
    assert response.status_code == 200
    assert not limits._active
    assert ("debate_completed" in response.text) == (status == "completed")
    assert client.get("/api/cases/"+case+"/status").json() == {
        "status":status, "trial_id":response.headers["x-trial-id"]}
    assert client.get(path).status_code == 409
    replay = client.get(path+"?rerun=true")
    assert replay.headers["x-trial-id"] != response.headers["x-trial-id"]
    assert "trial_finished" in caplog.text
    for secret in [key, CASE["facts"], "private sentinel"]:
        assert secret not in caplog.text + response.text
