"""Scripted evaluation pipeline. Never starts providers or touches user reports."""
import json
import sys
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest

import benchmark_campaign as campaign
import calibrate_reviewer as calibration
import evaluate
from app.api import evaluations
from app.main import app
from app.services.evaluation_trial import TrialResult
from score_evaluation import publish


def scripted_result():
    mark = dict(legal_validity=6, logical_coherence=7, precedent_support=0)
    turn = dict(argument="A public submission.", cited_chunks=[], retrieved_chunks=[])
    rounds = [dict(number=i, prosecution=turn, defence=turn, evaluation=dict(
        scores=dict(prosecution=mark, defence=mark), observations="Further clarification.")) for i in (1, 2, 3)]
    verdict = dict(verdict="Undecided on the disputed facts.", legal_reasoning="Record incomplete.",
                   decisive_round=3, strongest_prosecution="Fact A", strongest_defence="Fact B",
                   decisive_issue="Disclosure", what_turned_the_case="Disputed facts.",
                   round_impacts=[dict(round_number=i, impact="Unresolved.") for i in (1, 2, 3)])
    return TrialResult(status="abstained", registration=uuid4(), rounds=rounds, verdict=verdict)


@pytest.fixture
def isolated(tmp_path, monkeypatch):
    monkeypatch.setattr(campaign, "RUNS", tmp_path)
    monkeypatch.setattr(evaluations, "ROOT", tmp_path)
    monkeypatch.setattr(calibration, "ROOT", tmp_path / "_calibration")
    monkeypatch.setattr(campaign.settings, "GROQ_API_KEY", "fixture")
    monkeypatch.setattr(sys, "argv", ["benchmark_campaign.py", "run", "--name", "batch"])
    return tmp_path


def test_campaign_stop_resume_score_and_dashboard(isolated, monkeypatch):
    calls = []
    def execute(request, timeout):
        calls.append(request.provider)
        if len(calls) == 2:
            return TrialResult(status="failed", error="quota")
        return scripted_result()

    monkeypatch.setattr(evaluate, "execute", execute)
    assert campaign.main() == 1 and len(calls) == 2
    sys.argv.append("--resume")
    assert campaign.main() == 1  # original quota failure remains in denominator
    assert calls == ["ollama"] * 20 + ["groq"] * 20 + ["ollama"] * 60 + ["groq"] * 60
    monkeypatch.setattr(sys, "argv", ["benchmark_campaign.py", "score", "--name", "batch"])
    assert campaign.main() == 1 and len(calls) == 160
    root = isolated / "_campaigns" / "batch"
    for split, count in [("development", 5), ("holdout", 15)]:
        comparison = json.loads((root / (split + ".json")).read_bytes())
        assert comparison["comparable_review"] and len(comparison["paired"]) == count
    client = TestClient(app)
    response = client.get("/api/evaluations")
    assert response.status_code == 200 and "A public submission" not in response.text
    rows = response.json()
    assert len(rows) == 4
    assert sorted(r["recorded"] for r in rows) == [20, 20, 60, 60]
    assert len({r["cohort"] for r in rows}) == 2
    folder = isolated / "batch-groq-development"
    packets = json.loads((folder / "review-packets.json").read_bytes())
    key = next(k for k, p in packets.items() if p["kind"] == "argument")
    grade = dict(rubric=dict(issue=1, application=1, conclusion=1, rule_support=0,
                             engagement=0), pairs=[], uncited=[])
    other = grade | {"rubric": grade["rubric"] | {"issue": 2}}
    forms = [{key: grade}, {key: other}]
    assert publish(folder, forms)["disagreements"] == [key]
    resolved = publish(folder, forms, adjudication={key: grade})
    assert not resolved["disagreements"] and resolved["adjudicated"] == [key]
    with pytest.raises(ValueError):
        publish(folder, [forms[0]], adjudication=forms[0])
    (folder / "LA-001-r1.json").write_text("{}")
    stale = next(r for r in client.get("/api/evaluations").json() if r["name"] == folder.name)
    assert stale["review"] == "stale" and stale["values"]["accuracy"] is None


def test_calibration_correct_inverted_missing_and_drift(isolated, monkeypatch):
    forms = {}
    for key, (p, expected) in calibration.fixtures().items():
        if p["kind"] == "answer":
            forms[key] = expected
            continue
        supported = expected["support"] == "supported"
        item = dict(slot=1, claim=p.get("submission") or p["ruling"],
                    excerpt=p["citations"][0][0]["text"] if supported else "",
                    support=expected["support"], version="applicable")
        forms[key] = dict(pairs=[item], uncited=[])
        if p["kind"] == "argument":
            forms[key]["rubric"] = dict.fromkeys(
                ("issue", "application", "conclusion", "rule_support", "engagement"), 2 if supported else 0)
        else:
            forms[key].update({k: v for k, v in expected.items() if k != "support"})
    assert calibration.assess(forms)["passed"] == 12
    assert not calibration.assess({})["eligible"]
    monkeypatch.setattr(sys, "argv", ["calibrate_reviewer.py", "--ollama-review", "fixture"])
    def grade(packets, path, model):
        assert all("expected" not in p for p in packets.values())
        evaluate.save(path, forms)
        return forms
    monkeypatch.setattr(calibration, "local_reviews", grade)
    assert calibration.main() == 0 and calibration.approved("fixture")
    key = next(k for k, v in forms.items() if v.get("answer") == "yes")
    forms[key] = {"answer": "no"}
    assessment = calibration.assess(forms)
    assert not assessment["eligible"] and assessment["expected_vs_observed"]["yes/no"] == 1
    evaluate.save(calibration.ROOT / calibration.identity("fixture") / "grades.json", forms)
    assert not calibration.approved("fixture")
    monkeypatch.setattr(sys, "argv", ["campaign", "run", "--name", "reject", "--reviewer", "fixture"])
    with pytest.raises(SystemExit):
        campaign.main()
    assert not (isolated / "_campaigns").exists()
