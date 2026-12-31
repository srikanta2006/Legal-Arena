"""Boundary tests without model calls or persistent application data."""
from concurrent.futures import ThreadPoolExecutor
import json

import pytest
from fastapi.testclient import TestClient

from app.api import evaluations
from app.config import settings
from app.main import app
from app.services import case_service

CASE = dict(title="Case", facts="दिल्ली · A disputed record.", legal_question="What follows?",
            jurisdiction="India", applicable_laws=["IPC 378", "IPC 379"])


@pytest.fixture
def client(monkeypatch, tmp_path):
    monkeypatch.setattr(case_service, "_cases_db", {})
    monkeypatch.setattr(settings, "MOOT_DB", str(tmp_path / "moot.sqlite3"))
    monkeypatch.setattr(evaluations, "ROOT", tmp_path / "evaluations")
    with TestClient(app) as api:
        yield api


@pytest.mark.parametrize("bad", [
    dict(title="   "), dict(facts="\t"), dict(legal_question=""), dict(jurisdiction="  "),
    dict(applicable_laws=["IPC 378", " "]), dict(applicable_laws="IPC"),
    dict(facts=123), dict(prosecution_memory="untrusted"), dict(case_id="chosen-by-user"),
    dict(title="x" * 10001), dict(facts="x" * 100001),
])
def test_reject_invalid_registration(client, bad):
    response = client.post("/api/cases", json=CASE | bad)
    assert response.status_code == 422
    assert not case_service._cases_db


def test_missing_and_malformed(client):
    assert client.post("/api/cases", json={"title": "Missing inputs"}).status_code == 422
    assert client.post("/api/cases", content=b"{", headers={"Content-Type": "application/json"}).status_code == 422
    assert not case_service._cases_db


def test_concurrent_records_are_distinct(client):
    def register(i):
        response = client.post("/api/cases", json=CASE | {"title": f"  Record {i} "})
        return response.json(), response.headers["X-Case-Token"]
    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(register, range(8)))
    assert len({r["case_id"] for r, _ in rows}) == 8
    for i, (row, token) in enumerate(rows):
        assert row["title"] == f"Record {i}"
        assert row["facts"] == CASE["facts"] and row["applicable_laws"] == CASE["applicable_laws"]
        assert client.get("/api/cases/" + row["case_id"], headers={"X-Case-Token": token}).json() == row


@pytest.mark.parametrize("value", ["0", "-2", "many", "1.5", "9999"])
def test_invalid_rounds_before_stream(client, value):
    response = client.get("/api/debate/stream/missing", params={"max_rounds": value})
    assert response.status_code == 422


@pytest.mark.parametrize("data", [dict(side="judge"), dict(level="admin"), dict(revision=1)])
def test_invalid_moot_setup(client, data):
    assert client.post("/api/moot", json={"case_id": "absent", "side": "defence"} | data).status_code == 422


def test_session_boundaries(client):
    assert client.get("/api/moot").status_code == 422
    assert client.get("/api/moot", headers={"X-Moot-Session": "unknown"}).status_code == 404
    assert client.post("/api/moot", json={"case_id": "absent", "side": "prosecution"}).status_code == 404
    headers = {"X-Moot-Session": "unknown"}
    for path, payload in [("advance", {"revision": -1}), ("help", {"revision": "0", "action": "hint"}),
                          ("library", {"query": " "})]:
        assert client.post("/api/moot/" + path, json=payload, headers=headers).status_code == 422


def test_evaluations_public_projection(client):
    assert client.get("/api/evaluations").json() == []
    folder = evaluations.ROOT / "example"
    folder.mkdir(parents=True)
    (folder / "plan.json").write_text("{")
    assert client.get("/api/evaluations").json() == []
    private = "unpublished-sentinel"
    plan = dict(provider="ollama", model="fixture", split="development", jobs=["LA-001-r1"],
                private=private)
    (folder / "plan.json").write_text(json.dumps(plan))
    (folder / "summary.json").write_text(json.dumps({"trials": [
        dict(job="LA-001-r1", status="completed", seconds=3, query=private)]}))
    (folder / "metrics.json").write_text(json.dumps({"plan_hash": "changed", "review": private}))
    response = client.get("/api/evaluations")
    assert response.headers["cache-control"] == "no-store"
    assert private not in response.text
    row, = response.json()
    assert row["review"] == "stale" and row["calibration_recorded"] is False
    assert all(value is None for value in row["values"].values())
    assert row["cases"][0]["status"] == "completed"
