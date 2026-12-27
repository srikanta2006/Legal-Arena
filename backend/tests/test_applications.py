"""Applications must add something to the public record without weakening evidence checks."""
from types import SimpleNamespace

import pytest

from app.agents import courtroom as court
from app.rag.principles import Principle


def test_semantic_duplicate_preserves_rebuttal(monkeypatch):
    monkeypatch.setattr(court, "compare", lambda *args: [SimpleNamespace(status="similar")])
    prior = ["Delay in reporting undermines the reliability of this allegation."]
    assert court.duplicate_application("Late reporting makes that account less reliable.", prior)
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
            return court.Plea(issue=99 if first == "invalid" else 1, fact=1, position="supports",
                              application=prior if first == "repeat" else "The door was locked by the guard.")
        return court.Plea(issue=1, fact=2, position="limits",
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
        return court.Plea(issue=1, fact=1, position="supports", application="The guard owned the whole building.")
    monkeypatch.setattr(court, "ask", ask)
    monkeypatch.setattr(court, "audit", lambda *args: False)
    data = dict(side="prosecution", earlier_applications=[], prior_points=[], question="Who entered?")
    rule = Principle("access", "Access requires a key.", ("id",))
    assert court.draft_application(None, data, ["The guard appeared."], [rule], "", [])[2] is None
    assert len(attempts) == 2
