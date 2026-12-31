import asyncio
from concurrent.futures import ThreadPoolExecutor

import pytest
from fastapi.testclient import TestClient

from app.api.streaming import heartbeats
from app.config import settings
from app.main import app
from app.services.llm import reserve_call, ProviderLimitError


def test_idle_comments_do_not_restart_work():
    async def check():
        release = asyncio.Event()
        closed = asyncio.Event()

        async def frames():
            try:
                await release.wait()
                yield "data: example"
                await asyncio.Event().wait()
            finally:
                closed.set()

        stream = heartbeats(frames(), .01)
        assert (await anext(stream)).startswith(":")
        release.set()
        assert await anext(stream) == "data: example"
        assert (await anext(stream)).startswith(":")
        await stream.aclose()
        assert closed.is_set()
    asyncio.run(check())


def test_atomic_daily_cap(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, "MOOT_DB", str(tmp_path / "quota.db"))
    monkeypatch.setattr(settings, "DAILY_MODEL_CALLS", 3)

    def call(_):
        try:
            reserve_call()
            return True
        except ProviderLimitError:
            return False

    with ThreadPoolExecutor(4) as pool:
        assert sum(pool.map(call, range(10))) == 3
    with pytest.raises(ProviderLimitError):
        reserve_call()


def test_pacing_respects_trial_deadline(monkeypatch):
    from app.services import llm
    monkeypatch.setattr(settings, "MODEL_INTERVAL_SECONDS", 18)
    monkeypatch.setattr(llm, "_next_call", 0)
    token = llm.deadline.set(llm.time.monotonic() + 4)
    try:
        llm.pace_calls()
        with pytest.raises(TimeoutError):
            llm.pace_calls()
    finally:
        llm.deadline.reset(token)


def test_health_is_private(monkeypatch):
    def fail():
        raise RuntimeError("private-path")

    monkeypatch.setattr("app.deploy.check_storage", fail)
    with TestClient(app) as client:
        assert client.get("/health/live").status_code == 200
        result = client.get("/health/ready")
        assert result.status_code == 503
        assert result.json() == {"status": "unavailable"}


def test_bad_index_fails_startup(monkeypatch):
    monkeypatch.setattr(settings, "ENVIRONMENT", "production")
    monkeypatch.setattr("app.deploy.check_storage", lambda: None)
    monkeypatch.setattr("app.deploy.verify_index", lambda: pytest.fail("invalid index"))
    with pytest.raises(pytest.fail.Exception, match="invalid index"):
        with TestClient(app):
            pass
