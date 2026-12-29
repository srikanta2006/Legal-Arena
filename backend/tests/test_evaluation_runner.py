import argparse
import json
import subprocess
from datetime import date
from uuid import uuid4

import pytest
from pydantic import ValidationError

import evaluate
from app.services.evaluation_trial import TrialResult, Submission, configure
from app.config import settings


def args(**kwargs):
    defaults = dict(split="development", case=["LA-001"], provider="ollama", model="local",
                    timeout=300, repeats=3, swap=False)
    return argparse.Namespace(**(defaults | kwargs))


def test_split_and_roles_only_public_request():
    plan, jobs = evaluate.schedule(args(case=None, split="holdout", swap=True))
    assert len(jobs) == 60 and plan["rounds"] == 3
    assert jobs["LA-006-swap"].affirmative == "defence"
    req = jobs["LA-006-r1"]
    assert req.affirmative == "prosecution"
    assert req.as_of == date(2007, 12, 7)
    assert set(req.case.model_dump()) == {"facts", "title", "jurisdiction", "legal_question",
                                          "applicable_laws"}
    for forbidden in ("LA-006", "case_name", "actual_outcome", "required_points", "private"):
        assert forbidden not in req.model_dump_json()
    with pytest.raises(ValueError):
        evaluate.schedule(args(case=["LA-006"]))


def test_provider_configuration(monkeypatch):
    for name in ("LLM_PROVIDER", "GROQ_MODEL", "GROQ_API_KEY", "OLLAMA_MODEL", "LLM_BASE_URL"):
        monkeypatch.setattr(settings, name, None if name != "LLM_PROVIDER" else "groq")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "dummy")
    for provider in ("groq", "ollama"):
        _, jobs = evaluate.schedule(args(provider=provider, model="example"))
        configure(jobs["LA-001-r1"])
        assert settings.LLM_PROVIDER == provider
        assert getattr(settings, provider.upper() + "_MODEL") == "example"
        if provider == "ollama":
            assert settings.LLM_BASE_URL is None
        else:
            assert settings.LLM_BASE_URL == "https://api.groq.com/openai/v1"


def test_resume_preserves_failure_and_rejects_drift(monkeypatch, tmp_path):
    plan, jobs = evaluate.schedule(args())
    folder = tmp_path / "interrupted"
    quota = TrialResult(status="failed", error="quota")
    monkeypatch.setattr(evaluate, "execute", lambda *_: quota)
    assert evaluate.run(folder, plan, jobs)["pending"] == 2
    first = (folder / "LA-001-r1.json").read_bytes()
    with pytest.raises(FileExistsError):
        evaluate.run(folder, plan, jobs)
    with pytest.raises(ValueError):
        evaluate.run(folder, plan | {"model": "another"}, jobs, True)
    calls = []

    def time_out(*_):
        calls.append(1)
        return TrialResult(status="timeout", error="deadline")

    monkeypatch.setattr(evaluate, "execute", time_out)
    for _ in range(2):
        result = evaluate.run(folder, plan, jobs, True)
        assert result["statuses"] == {"failed": 1, "timeout": 2}
        assert len(calls) == 2
    assert (folder / "LA-001-r1.json").read_bytes() == first


def test_unfinished_job_recovers(monkeypatch, tmp_path):
    plan, jobs = evaluate.schedule(args(repeats=1))
    folder = tmp_path / "trial"

    def interrupt(*_):
        raise KeyboardInterrupt

    monkeypatch.setattr(evaluate, "execute", interrupt)
    with pytest.raises(KeyboardInterrupt):
        evaluate.run(folder, plan, jobs)
    assert json.loads((folder / "summary.json").read_bytes())["pending"] == 1
    assert not (folder / "LA-001-r1.json").exists()
    monkeypatch.setattr(evaluate, "execute", lambda *_: TrialResult(status="failed", error="provider"))
    assert evaluate.run(folder, plan, jobs, True)["pending"] == 0


@pytest.mark.parametrize("error,status", [
    (subprocess.TimeoutExpired("secret", 1), "timeout"),
    (subprocess.CalledProcessError(1, "secret"), "failed"),
])
def test_worker_errors_are_sanitized(monkeypatch, error, status):
    _, jobs = evaluate.schedule(args())

    def fail(*args, **kwargs):
        assert kwargs["timeout"] == 5 and kwargs["stderr"] == subprocess.DEVNULL
        raise error

    monkeypatch.setattr(subprocess, "run", fail)
    result = evaluate.execute(jobs["LA-001-r1"], 5)
    assert result.status == status
    assert "secret" not in result.model_dump_json()


def test_invalid_public_records_fail_closed():
    with pytest.raises(ValidationError):
        Submission(argument="argument", cited_chunks=["unseen"], retrieved_chunks=[])
    with pytest.raises(ValidationError):
        Submission(argument="argument", cited_chunks=[], retrieved_chunks=[], memory={"private": 1})
    with pytest.raises(ValidationError):
        TrialResult(status="completed", registration=uuid4(), rounds=[])
