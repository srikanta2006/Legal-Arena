"""Applications must add something to the public record without weakening evidence checks."""
from types import SimpleNamespace

import pytest

from app.agents import courtroom as court
from app.rag.principles import Principle


def test_semantic_duplicate_preserves_rebuttal(monkeypatch):
    monkeypatch.setattr(court, "compare", lambda *args: [SimpleNamespace(status="similar")])
    prior = ["Delay in reporting undermines the reliability of this allegation."]
    assert court.duplicate_application("Late reporting makes that account less reliable.", prior)
    assert not court.duplicate_application("Late reporting makes that account less reliable.", prior, retry=True)
    assert court.duplicate_application(prior[0], prior, retry=True)
    assert not court.duplicate_application("Delay in reporting does not undermine reliability.", prior)


@pytest.mark.parametrize("first", ["repeat", "invalid", "unsupported"])
def test_private_redraft_binds_reviewed_fact(monkeypatch, first):
    facts = ["The door was locked.", "The guard retained a key."]
    rule = Principle("control", "Access requires a means of entry.", ("key",))
    prior = "The locked door prevented people from entering."
    data = dict(side="defence", earlier_applications=[prior], prior_points=[], question="Who had access?")
    requests = []
    def ask(model, schema, instruction, payload):
        requests.append(payload)
        if len(requests) == 1:
            return court.Plea(response="challenge", conclusion="Access remains uncertain.", issue=99 if first == "invalid" else 1, fact=1, position="supports",
                              application=prior if first == "repeat" else "The door was locked by the guard.")
        return court.Plea(response="challenge", conclusion="Access remains uncertain.", issue=1, fact=2, position="limits",
                          application="The guard retained a key so the lock alone cannot exclude access.")
    monkeypatch.setattr(court, "ask", ask)
    monkeypatch.setattr(court, "compare", lambda *args: [SimpleNamespace(status="distinct")])
    monkeypatch.setattr(court, "audit", lambda m, text, f, q, r: q["selected_fact"] == facts[1])
    chosen, fact, plea = court.draft_application(None, data, facts, [rule], "Who had access?", [])
    assert chosen == rule and fact == facts[1] and plea.fact == 2
    assert len(requests) == 2 and "revision" in requests[1]
    assert "locked by the guard" not in str(requests[1])


def test_failed_review_cannot_be_published(monkeypatch):
    attempts = []
    def ask(*args):
        attempts.append(1)
        return court.Plea(response="challenge", conclusion="Access remains uncertain.", issue=1, fact=1, position="supports", application="The guard owned the whole building.")
    monkeypatch.setattr(court, "ask", ask)
    monkeypatch.setattr(court, "audit", lambda *args: False)
    data = dict(side="prosecution", earlier_applications=[], prior_points=[], question="Who entered?")
    rule = Principle("access", "Access requires a key.", ("id",))
    assert court.draft_application(None, data, ["The guard appeared."], [rule], "", [])[2] is None
    assert len(attempts) == 2


def test_expanded_repetition_and_speculative_story():
    old = "Warehouse audit showed boxes missing, which limits the scope of the alternative explanations for the loss."
    longer = ("The warehouse audit showing boxes missing limits the scope of alternative explanations for the loss, "
              "which satisfies the rule that circumstances supporting conviction must be fully established.")
    assert court.duplicate_application(longer, [old])
    assert not court.audit(None, "The lost badge could have been a ruse to cover their tracks.",
                           ["The badge was lost."], "Who entered?", ["Proof is required."])


def test_discovery_cannot_be_disposed_of_by_magistrate_absence_alone():
    assert not court.audit(None, "The confession is barred under the discovery exception because no magistrate attended.",
                           ["No magistrate attended."], "What may be proved?", ["A limited discovery rule applies."])


@pytest.mark.parametrize("response,conclusion,published", [
    ("challenge", "Exclusive access remains unproved.", True),
    ("challenge", "", False),
    ("concede", "IPC Section 999 proves access.", False),
])
def test_counterpoint_and_conclusion_review(monkeypatch, response, conclusion, published):
    data = dict(irac=True, side="defence", earlier_applications=[], prior_points=[],
                question="Who had access?", counterpoint={"turn": "Prosecution R1", "premise": "The door was locked."})
    facts = ["The guard retained a key."]
    rule = Principle("control", "A key enables access.", ("key",))
    def ask(model, schema, instruction, payload):
        if schema is court.Plea:
            return court.Plea(issue=1, fact=1, position="limits", response=response,
                              application="The guard retained a key so the lock does not exclude entry.",
                              conclusion=conclusion)
        assert payload["issue"]["counterpoint"] == data["counterpoint"]
        assert conclusion in payload["application"]
        return court.Audit(supported=True, answers_question=True, assumes_missing_fact=False)
    monkeypatch.setattr(court, "ask", ask)
    assert bool(court.draft_application(None, data, facts, [rule], "Who had access?", [])[2]) == published


def test_request_is_not_consent_and_silence_is_not_proof():
    facts = ["The organiser asked for permission.", "The gathering was peaceful."]
    for claim in ("Asking for permission establishes consent.",
                  "The peaceful gathering was unarmed and protected."):
        assert not court.audit(None, claim, facts, "What happened?", [])


def test_question_repetition_cannot_become_a_finding():
    from app.agents.judge import supported_finding
    assert not supported_finding(None, "The evidence does not exclude innocent explanations.",
                                 ["A scarf was found."], "Does the evidence exclude innocent explanations?", [])
    assert not supported_finding(None, "The record establishes theft at the taking, but later conversion remains open.",
                                 ["Permission was requested but conditional."],
                                 "Does the record establish theft at the taking or later conversion?", [])


def test_matching_conclusion_cannot_be_labeled_challenge(monkeypatch):
    data = dict(irac=True, side="defence", earlier_applications=[], prior_points=[],
                question="Who had access?", counterpoint={"conclusion": "Access is unproved."})
    rule = Principle("control", "Access requires a key.", ("key",))
    def ask(*args):
        return court.Plea(issue=1, fact=1, position="limits", response="challenge",
                          application="The guard lost the only key to the building.",
                          conclusion="Access is unproved")
    monkeypatch.setattr(court, "ask", ask)
    assert court.draft_application(None, data, ["The guard lost a key."], [rule], "", [])[2] is None


def test_failed_redraft_rotates_premises(monkeypatch):
    facts = ["The door was locked.", "The guard held a key."]
    rule = Principle("access", "A lock limits entry.", ("key",))
    data = dict(side="defence", used_issue_fact_pairs=[("access", 1)],
                earlier_applications=[], prior_points=[], question="Who had access?")
    def ask(*args):
        return court.Plea(issue=1, fact=1, position="supports", response="challenge",
                          application="The door was locked against visitors.", conclusion="Entry is disputed.")
    monkeypatch.setattr(court, "ask", ask)
    assert court.draft_application(None, data, facts, [rule], "", [])[1:] == (facts[1], None)
