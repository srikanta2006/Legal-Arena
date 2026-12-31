from concurrent.futures import ThreadPoolExecutor
from uuid import uuid4

import pytest
from pydantic import ValidationError
from app import observability as obs
from app.config import settings


@pytest.fixture
def events(monkeypatch):
    rows = []
    monkeypatch.setattr(settings, "OBSERVABILITY_ENABLED", True)
    monkeypatch.setattr(obs, "sink", rows.append)
    return rows


def test_closed_schema_and_failure_isolation(events, monkeypatch, caplog):
    for field in ("query", "prompt", "token", "case_id", "agent", "error_code"):
        with pytest.raises(ValidationError):
            obs.Event(event="agent", **{field:"private sentinel"})
    monkeypatch.setattr(obs, "dropped", 0)
    obs.emit("agent", prompt="private sentinel")
    def broken(_):
        raise OSError("private sentinel")
    monkeypatch.setattr(obs, "sink", broken)
    with obs.span("agent"):
        pass
    assert not events and obs.dropped == 2 and "sentinel" not in caplog.text


def test_isolated_correlation(events):
    from app.graph.nodes import isolated_call
    ids = [uuid4().hex for _ in range(8)]
    def run(key):
        def private(data):
            assert "unknown" not in obs.current.get()
            with obs.span("retrieval"):
                pass
        with obs.scope(debate_id=key, unknown="excluded"):
            isolated_call(private, {})
    with ThreadPoolExecutor(4) as pool:
        list(pool.map(run, ids))
    assert sorted(row.debate_id for row in events) == sorted(ids)
    assert not obs.current.get()


def test_reported_usage_and_unknown(events, monkeypatch):
    from types import SimpleNamespace
    from app.services import llm
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(settings, "LLM_BASE_URL", None)
    monkeypatch.setattr(settings, "TOKEN_USAGE_TRACKING", True)
    model = llm.get_llm()
    metadata = {"token_usage":{"prompt_tokens":5,"completion_tokens":2,"total_tokens":7}}
    message = SimpleNamespace(usage_metadata={"total_tokens":7})
    reply = SimpleNamespace(llm_output=metadata, generations=[SimpleNamespace(message=message)])
    monkeypatch.setattr(llm.ChatOpenAI, "_generate", lambda *args, **kw:reply)
    model._generate([])
    metadata.clear()
    model._generate([])
    monkeypatch.setattr(settings, "TOKEN_USAGE_TRACKING", False)
    model._generate([])
    assert [e.total_tokens for e in events] == [7,7,None]
    assert [e.input_tokens for e in events] == [5,None,None]


def test_retrieval_counts(events, monkeypatch):
    from types import SimpleNamespace
    from langchain_core.documents import Document
    from app.rag import retriever
    docs = [Document(page_content="private", metadata={"document_id":i}) for i in ["a","a","b"]]
    monkeypatch.setattr(retriever, "get_vectorstore", lambda:SimpleNamespace(similarity_search=lambda **kw:docs))
    retriever.retrieve("secret", hybrid=False)
    row, = events
    assert (row.dense,row.retrieval_count,row.chunks) == (3,2,2)
    assert "secret" not in row.model_dump_json()


def test_dashboard_ownership_and_rollups(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.observability.storage import writer, save, database
    from app.services import case_service
    from app.models.schemas import CaseCreate
    monkeypatch.setattr(settings, "MOOT_DB", str(tmp_path/"moot.sqlite3"))
    record, token = case_service.register(CaseCreate(title="secret", facts="private", jurisdiction="India",
                                                    legal_question="test", applicable_laws=[]))
    case = record.case.case_id
    ids = [uuid4().hex for _ in range(2)]
    with writer():
        for n, debate in enumerate(ids):
            with obs.scope(mode="simulation", provider="ollama", case_id=obs.identity(case if n==0 else "other"),
                           debate_id=debate):
                obs.emit("trial_started", status="started")
                with obs.span("agent",agent="judge",round=1):
                    obs.emit("model", model="fixture", latency_ms=15, total_tokens=4)
                    obs.emit("model", model="fixture", latency_ms=20)
                obs.emit("trial_finished", latency_ms=100+n)
    client = TestClient(app)
    base = "/api/observability/"
    url = base+"overview"
    path = base+"trials/"
    assert client.get(url).status_code == 404
    headers = {"X-Case-ID":case, "X-Case-Token":token}
    mine = client.get(url,headers=headers).json()
    assert mine["total"] == 1 and mine["trials"][0]["id"] == ids[0]
    assert client.get(path+ids[1],headers=headers).status_code == 404
    timeline = client.get(path+ids[0],headers=headers)
    assert timeline.json()["total"] == 5 and "case_id" not in timeline.text
    monkeypatch.setattr(settings, "OBSERVABILITY_DASHBOARD_ENABLED", True)
    monkeypatch.setattr(settings, "OBSERVABILITY_OPERATOR_TOKEN", "a"*32)
    assert client.get(url).status_code == 403
    operator = {"Authorization":"Bearer "+"a"*32}
    report = client.get(url+"?limit=1&model=fixture",headers=operator).json()
    assert len(report["trials"]) == 1 and report["total"] == 2
    m = report["metrics"]
    assert m["tokens"] == 8 and m["reported"] == 2 and m["calls"] == 4
    assert m["latency"]["p95"] == 101 and m["agents"]["judge"]["latency"]["samples"] == 2
    assert client.get(url+"?provider=groq",headers=operator).json()["total"] == 0
    assert client.delete("/api/cases/"+case,headers=headers).status_code == 204
    save([obs.Event(event="agent",debate_id=ids[0],case_id=obs.identity(case))])
    with database() as db:
        assert not db.execute("SELECT * FROM events WHERE debate=?", (ids[0],)).fetchall()


def test_retention_and_degradation(monkeypatch):
    from app.observability import storage
    from datetime import datetime, timezone, timedelta
    storage.save([obs.Event(event="request", timestamp=datetime.now(timezone.utc)-timedelta(days=100))])
    storage.save([])
    with storage.database() as db:
        assert not db.execute("SELECT * FROM events").fetchall()
    monkeypatch.setattr(obs, "dropped", 0)
    monkeypatch.setattr(storage,"save",lambda batch:1/0)
    with storage.writer():
        obs.emit("request")
    assert obs.dropped > 0


def test_boolean_verification_and_model_redaction(events, monkeypatch):
    from app.agents.courtroom import audit
    from app.agents.elements import verify_premise
    from app.observability.metrics import metrics
    assert audit(None, "selected rule", [], "", []) is False
    assert verify_premise(None, None, "confession made to a police officer",
                          "supported", "private sentinel") is False
    assert metrics(events)["failed_checks"] == {"application":1,"premise":1}
    assert all("sentinel" not in row.model_dump_json() for row in events)
    monkeypatch.setattr(settings, "GROQ_API_KEY", "credential-fixture")
    with pytest.raises(ValidationError):
        obs.Event(event="model", model="credential-fixture")


def test_model_counting_per_attempt(events,monkeypatch):
    from app.services import llm
    from app.observability.metrics import metrics
    import httpx
    from types import SimpleNamespace
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(settings, "LLM_BASE_URL", None)
    monkeypatch.setattr(llm.time, "sleep", lambda x:None)
    response = httpx.Response(429, request=httpx.Request("POST","https://example.invalid"))
    model = llm.get_llm()
    def generate(self, *args, **kwargs):
        if not events:
            raise llm.RateLimitError("private diagnostic", response=response, body=None)
        return SimpleNamespace(llm_output={}, generations=[])
    monkeypatch.setattr(llm.ChatOpenAI, "_generate",generate)
    llm.invoke_with_backoff(SimpleNamespace(invoke=model._generate), [])
    summary = metrics(events)
    assert summary["calls"] == 2 and summary["retries"] == 1
    assert summary["failed_calls"] == 1 and summary["tokens"] is None
    assert summary["corrections"] == 0


def test_moot_scope_and_resume(monkeypatch, tmp_path):
    from app.services import moot_store
    from app.models.moot import Session
    from app.models.schemas import CaseCreate
    from app.services.case_service import create_case
    from app.main import app
    from fastapi.testclient import TestClient
    from app.api.moot import context
    from app.observability.storage import writer
    monkeypatch.setattr(settings, "MOOT_DB", str(tmp_path/"moot.db"))
    case = create_case(CaseCreate(title="secret", facts="private", jurisdiction="India",
                                   legal_question="test", applicable_laws=[]))
    session = Session(case=case, side="defence", level="expert", facts=["private"], authorities=[])
    token = moot_store.save_new(session)
    with writer(), context(session):
        obs.emit("trial_started",status="started")
    client = TestClient(app)
    client.headers["X-Moot-Session"] = token
    assert client.get("/api/moot").json()["debate_id"] == session.debate_id
    result = client.get("/api/observability/overview?level=expert")
    assert result.json()["trials"][0]["id"] == session.debate_id
    assert "private" not in result.text and token not in result.text
    assert client.delete("/api/moot").status_code==204
    assert client.get("/api/observability/overview").status_code==404
