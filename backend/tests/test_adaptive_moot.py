"""Permission boundaries and persistence for adaptive moot sessions."""
from types import SimpleNamespace
import pytest
from fastapi.testclient import TestClient

from app.graph import moot
from app.main import app
from app.rag.ingest import split_documents
from app.rag.seed import load_sections
from app.services import moot_help, moot_store
from app.config import settings
from evaluate_debate import CASES


@pytest.fixture
def court(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MOOT_DB", str(tmp_path / "moot.sqlite3"))
    docs = [d for d in split_documents(load_sections()) if d.metadata["code"] == "LALITA"]
    monkeypatch.setattr(moot, "retrieve", lambda *args, **kwargs: docs)
    client = TestClient(app)
    registration = client.post("/api/cases", json=CASES["lalita"])
    client.headers["X-Case-Token"] = registration.headers["X-Case-Token"]
    case = registration.json()
    def begin(level):
        ticket = client.post("/api/moot", json=dict(case_id=case["case_id"], side="prosecution",
                                                   level=level)).json()
        client.headers["X-Moot-Session"] = ticket["token"]
        return client, ticket["session"]
    return begin


@pytest.mark.parametrize("level,action,allowed", [
    ("expert", "review", False), ("expert", "research", False), ("expert", "hint", False),
    ("assisted", "review", False), ("assisted", "hint", False), ("assisted", "research", True),
    ("guided", "review", True), ("guided", "hint", True), ("guided", "research", True)])
def test_capabilities(court, monkeypatch, level, action, allowed):
    client, initial = court(level)
    token = client.headers["X-Moot-Session"]
    assert bool(initial["authorities"]) == (level != "expert")
    seen = []
    monkeypatch.setattr(moot_help, "get_llm", lambda: None)
    def choose(model, schema, instructions, data):
        seen.append(data)
        return schema(authority=1, focus="fact")
    monkeypatch.setattr(moot_help, "ask", choose)
    draft = dict(premise=1, application="Sensitive unfinished thought", conclusion="Private draft.")
    request = dict(action=action, revision=0, question="Private research string",
                   draft=draft if action == "review" else None)
    assert client.post("/api/moot/help", json={**request, "level":"guided"}).status_code == 422
    response = client.post("/api/moot/help", json=request)
    assert response.status_code == (200 if allowed else 403)
    assert len(seen) == int(allowed)
    saved = moot_store.read(token)
    assert saved.usage == ({action: 1} if allowed else {})
    assert saved.level == level and saved.revision == int(allowed)
    assert "Private research" not in saved.model_dump_json()
    assert "Sensitive unfinished" not in saved.model_dump_json()
    state = moot.public_state(saved)
    assert not {"usage", "level", "authorities", "draft"} & state.keys()
    if allowed:
        assert client.post("/api/moot/help", json=request).status_code == 409
        assert ("draft" in seen[0]) == (action == "review")
        if action == "research":
            assert "opponent" not in seen[0] and "facts" not in seen[0]


def test_manual_research_and_brief(court, monkeypatch):
    client, _ = court("expert")
    lib = client.post("/api/moot/library", json={"query":"Lalita Kumari"}).json()
    keys = [s["metadata"]["chunk_id"] for s in lib[:2]]
    assert len(keys) == 2
    assert client.post("/api/moot/library", json={"query":"IPC Section 378"}).json()
    brief = dict(submission="Disclosure requires registration. The parent reported a kidnapping and police initially took no action. Registration was required.",
                 premises=[1,2], citations=keys)
    def send(arg):
        return client.post("/api/moot/advance", json=dict(revision=0,argument=arg))
    for bad in (dict(citations=["invented"]),dict(premises=[0]),dict(submission="Section 999 IPC. This is fabricated.")):
        assert send(brief | bad).status_code == 422
    assert send(brief | dict(question="Section 999 IPC?")).status_code == 422
    assert send(brief | dict(question="Two? Questions?")).status_code == 422
    assert send(dict(premise=1,application="Parent reported a kidnapping.",conclusion="Reported.")).status_code == 422
    seen = []
    def review(sentences, sources, **kwargs):
        seen.append(sentences)
        return SimpleNamespace(findings=[SimpleNamespace(status="supported", statement_id=1)])
    monkeypatch.setattr(moot, "verify_claims", review)
    response = send(brief | dict(question="What part of the record is disputed?"))
    assert response.status_code == 200
    speech = response.json()["current"][0]
    assert len(seen[1]) == 3 and speech["irac"]["authorities"] == keys
    assert "What part of the record is disputed?" in speech["argument"]
    assert "Record facts" in speech["argument"]
    assert client.get("/api/moot").json()["authorities"] == []
    client, _ = court("assisted")
    assert send(brief).status_code == 422
    assert client.post("/api/moot/help", json=dict(revision=0,action="research",draft=dict(
        premise=1,application="Private text",conclusion="Draft"))).status_code == 422


def test_help_failure_does_not_advance_or_retain_draft(court, monkeypatch):
    client, session = court("guided")
    monkeypatch.setattr(moot_help, "get_llm", lambda: None)
    def unavailable(*args):
        raise RuntimeError("sensitive context")
    monkeypatch.setattr(moot_help, "ask", unavailable)
    failed = client.post("/api/moot/help", json=dict(revision=0, action="hint"))
    assert failed.status_code == 503 and "sensitive" not in failed.text
    assert client.get("/api/moot").json() == session
    monkeypatch.setattr(moot_help, "ask", lambda *args: moot_help.Selection(authority=9999, focus="fact"))
    result = client.post("/api/moot/help", json=dict(revision=0, action="research")).json()
    assert result["authority"] is None
    assert result["session"]["next_turn"] == session["next_turn"]
    assert result["session"]["history"] == []


@pytest.mark.parametrize("action", ["expire", "delete", "case"])
def test_session_retention(court, action):
    client, session = court("assisted")
    token = client.headers["X-Moot-Session"]
    with moot_store.database() as db:
        stored, = db.execute("SELECT token FROM moot").fetchone()
        assert token != stored
        if action == "expire":
            db.execute("UPDATE moot SET touched=0")
    if action == "case":
        assert client.delete("/api/cases/"+session["case"]["case_id"]).status_code == 204
    elif action == "delete":
        assert client.delete("/api/moot").status_code == 204
    assert client.get("/api/moot").status_code == 404
