import pytest

from app.agents.elements import (Selections, assess, checklist, gaps, limited_result,
                                 PremiseCheck, verify_premise, event_context, time_gap)
from app.rag.principles import Principle


def review(readings, facts=("A guard moved the crate.",)):
    checks = {("theft", "movement"): Principle("taking", "Test", ("source",))}
    answers = iter(readings)
    def ask(model, schema, instruction, data):
        if schema is PremiseCheck:
            return schema(relation="direct", excerpt=data["fact"])
        assert schema is Selections and set(data) == {"facts", "conditions", "event_context"}
        return schema(findings=[dict(element=1, fact=i, status=s) for i, s in next(answers)])
    return assess(None, ask, list(facts), checks)


@pytest.mark.parametrize("rows,expected", [
    ([(1, "supported")], "supported"),
    ([(1, "contradicted")], "contradicted"),
    ([(0, "missing")], "missing"),
    ([(2, "supported")], "unverified"),
    ([(1, "supported"), (1, "supported")], "unverified"),
    ([], "unverified"),
])
def test_require_two_valid_readings(rows, expected):
    result = review([rows, rows])
    assert result[0].status == expected
    assert bool(gaps(result)) == (expected != "supported")
    assert result[0].authorities == ("source",)


def test_disagreement_and_disputed_premises():
    yes = [(1, "supported")]
    assert review([yes, [(1, "contradicted")]])[0].status == "unverified"
    assert review([yes, yes], ["The guard denies moving the crate."])[0].status == "disputed"


def test_conjunctive_conditions_and_discretion():
    item = review([[(1, "supported")]] * 2)[0]
    gap = item.model_copy(update={"condition": "intent", "status": "missing", "fact": None})
    assert "intent" in limited_result([item, gap])
    assert limited_result([item, gap.model_copy(update={"required": False})]) is None


def test_unrelated_authority_does_not_create_conditions():
    other = Principle("necessity", "Test", ("in-ipc-s378:chunk:0",))
    assert not checklist([other], "Is there private defence?")
    assert not assess(None, None, [], {})


def test_background_and_invented_excerpts_cannot_verify_a_premise():
    for relation, text in [("background", "The door closed."), ("direct", "The guard entered.")]:
        def ask(*args):
            return PremiseCheck(relation=relation, excerpt=text)
        assert not verify_premise(ask, None, "entry", "supported", "The door closed.")


def test_temporal_interruption_is_uncertainty_and_new_threat_matters():
    facts = ["The door was open.", "Someone charged.", "A guard intervened.", "The resident pushed him."]
    assert event_context(facts) == (2, 3, 4)
    assert time_gap(facts, event_context(facts))
    facts.insert(3, "The attacker lunged again.")
    assert not time_gap(facts, event_context(facts))


def test_two_votes_for_background_are_insufficient():
    facts = ["The shop opened.", "Someone charged.", "The resident pushed him."]
    def ask(*args):
        return Selections(findings=[dict(element=1, fact=1, status="supported")])
    checks = {("private defence", "danger"): Principle("duration", "Test", ("source",))}
    result = assess(None, ask, facts, checks)[0]
    assert result.status == "unverified" and result.fact is None
