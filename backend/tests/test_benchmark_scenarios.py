import json
from benchmark_scenarios import SCENARIOS, normalized, summarize


def test_scenario_inputs_and_reuse():
    assert len(SCENARIOS) == 8
    assert all(case["applicable_laws"] for case in SCENARIOS.values())
    assert normalized("I agree that A report matters.") == normalized("A report matters!")
    assert normalized("A report matters.") != normalized("A report does not matter.")


def test_partial_stream_does_not_produce_totals_or_verdict(tmp_path):
    path = tmp_path / "public.jsonl"
    events = [{"event": "case_started", "case_id": "fixture"}]
    for side in ("prosecution", "defence"):
        events.append({"event": side + "_completed", "data": {side + "_argument": "Same point.",
            side + "_sources": [{"metadata": {"chunk_id": "fixture"}}]}})
    events.append({"event": "error", "message": "Turn withheld"})
    path.write_text("\n".join(map(json.dumps, events)), encoding="utf8")
    result = summarize(path)
    assert result["status"] == "withheld"
    assert result["verdict"] is None and result["round_totals"] == []
    assert result["cross_speaker_reuse"] == [["prosecution R1", "defence R1"]]
