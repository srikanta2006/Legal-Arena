import pytest

from app.agents.conditional import BranchDraft, BranchReview, conditional_argument
from app.agents.courtroom import duplicate_application
from app.rag.principles import Principle


def test_force_arguments_share_condition_but_take_opposing_positions():
    from app.agents.conditional import scoped_effect
    rule = Principle("duration", "Defence lasts while danger continues.", ("in-2023-45-s40:chunk:0",))
    prosecution = scoped_effect("prosecution", rule)
    defence = scoped_effect("defence", rule)
    assert prosecution.endswith("weaker") and defence.endswith("stronger")
    assert prosecution.rsplit(" ", 1)[0] == defence.rsplit(" ", 1)[0]
    assert "justified" not in defence


def test_discovery_scope_and_failed_search():
    from app.agents.conditional import scoped_effect
    from app.agents.elements import verify_premise
    rule = Principle("discovery", "Limited discovery rule.", ("in-iea-s27:chunk:0",))
    assert "causal link" in scoped_effect("prosecution", rule)
    assert not verify_premise(None, None, "confession made to a police officer", "supported",
                              "The detainee waited in a cell.")
    assert not verify_premise(None, None, "a new discovery resulting from that information", "supported",
                              "They searched the park but found nothing.")


def test_conditional_rebuttal_keeps_original_fact_id():
    from app.agents.conditional import Reply
    rule = Principle("duration", "Protection depends on continuing danger.", ("in-2023-45-s40:chunk:0",))
    facts = ["A threat was made.", "A guard intervened.", "The attacker paused."]
    data = dict(side="defence", question="Was danger ongoing?", phase="rebuttal",
                challenge="What limits the argument?", counterpoint={"premise": facts[1]},
                earlier_applications=[], facts={2: facts[1], 3: facts[2]})
    def ask(model, schema, instruction, request):
        if schema is Reply:
            assert request["choices"] == {1: facts[2]}
            return Reply(choice=1, interpretation="the attacker paused only briefly",
                         reason="the guard's arrival alone cannot establish lasting safety")
        assert request["selected_fact"] == facts[2]
        return BranchReview(grounded=True, follows_rule=True, responsive=True, invents_event=False)
    result = conditional_argument(None, ask, data, rule, facts, {("duration", 2)}, duplicate_application)
    assert result[0] == 3 and "because" in result[2]


@pytest.mark.parametrize("mode", ["valid", "invented", "irrelevant", "citation", "unknown", "repeat", "used"])
def test_reviewed_public_branch(mode):
    facts = ["A guard intervened between them."]
    rule = Principle("duration", "Protection depends on continuing danger.", ("source",))
    premise = "the guard's intervention interrupted the attack"
    effect = "the need for immediate protection becomes less clear"
    data = dict(side="defence", facts={1: facts[0]}, question="Did danger continue?",
                phase="response", challenge="What changed?", earlier_applications=[])
    if mode == "repeat":
        data["earlier_applications"].append(f"If {premise}, then {effect}.")
    reviews = []
    def ask(model, schema, instruction, request):
        if schema is BranchDraft:
            return schema(fact=42 if mode == "unknown" else 1, interpretation=premise,
                          consequence="See IPC Section 999" if mode == "citation" else effect)
        assert schema is BranchReview
        reviews.append(request)
        return schema(grounded=True, follows_rule=True, responsive=mode != "irrelevant",
                      invents_event=mode == "invented")
    result = conditional_argument(None, ask, data, rule, facts,
                                  {("duration", 1)} if mode == "used" else set(), duplicate_application)
    if mode == "valid":
        assert result == (1, premise, effect)
        assert reviews[0]["selected_fact"] == facts[0]
    else:
        assert result is None
    if mode in {"citation", "unknown", "repeat", "used"}:
        assert not reviews


def test_hypothesis_is_neither_evidence_nor_fallback(monkeypatch):
    from types import SimpleNamespace
    from app.agents import judge
    from app.models.issues import Submission
    premise = "access was exclusive"
    text = f"If {premise}, then the key would identify the entrant."
    item = Submission(turn="Prosecution R1", issue="access", rule="Access requires a key.",
                      authorities=("source",), premise=1, premise_status="recorded", hypothesis=premise,
                      application=text, conclusion="It depends on exclusivity.", responds_to=None,
                      opposing_premise=None, response="opening")
    public = "Application — " + text
    issue = SimpleNamespace(submissions={"prosecution": item}, contested=[])
    row = SimpleNamespace(round_number=1, issue_record=issue, prosecution_argument=public,
                          defence_argument="No further evidence.", evaluation=SimpleNamespace(observations="Open."))
    monkeypatch.setattr(judge, "describe_issue", lambda obj: "Access")
    monkeypatch.setattr(judge, "public_rules", lambda *args: [Principle("access", item.rule, ("source",))])
    def decide(model, schema, instruction, data):
        assert premise not in str(data)
        assert data["rounds"][0]["prosecution"]["conditional_only"]
        return schema(conclusion="Unsupported.", limitation="", decisive_round=1, supporting_round=1,
                      strongest_prosecution_round=1, strongest_defence_round=1, accepted_side="prosecution")
    monkeypatch.setattr(judge, "ask", decide)
    monkeypatch.setattr(judge, "supported_finding", lambda model, claim, *args: premise in claim)
    result = judge._local_verdict(None, dict(debate_history=[row], case_facts="A key was found.",
                                            legal_question="Who entered?"),
                                  '[{"evaluation":{}, "defence":{"argument":"No further evidence."}}]',
                                  {"source": SimpleNamespace(metadata={"chunk_id": "source"})})
    assert result.verdict.startswith("Insufficient support")
