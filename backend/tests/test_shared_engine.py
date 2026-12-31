"""Backend-independent checks. No provider key, network or mutable vector index needed."""
import pytest
from langchain_core.runnables import RunnableLambda

from app.agents import courtroom, judge, prosecution, defence, conditional
from app.agents.progression import application
from app.graph.debate_graph import create_debate_graph
from app.rag.citations import evidence
from app.rag.ingest import split_documents
from app.rag.seed import load_sections
from app.services import llm
from benchmark_scenarios import SCENARIOS


@pytest.fixture(scope="module")
def corpus():
    return split_documents(load_sections())


@pytest.mark.parametrize("case,required", [
    ("fir", {"disclosure", "truth testing"}),
    ("arrest", {"necessity", "judicial scrutiny"}),
    ("circumstantial", {"complete chain", "burden"}),
    ("private_defence", {"duration", "necessity"}),
    ("confession", {"police confession", "discovery"}),
    ("theft", {"taking", "conversion"}),
    ("bail", {"cooperation", "witness protection"}),
    ("constitutional", {"protected activity", "assembly restrictions"}),
])
def test_court_reconstructs_only_public_sources(corpus, case, required):
    state = SCENARIOS[case]
    available = evidence(corpus)
    pool = courtroom.candidate_rules(state, available)
    checks = judge.elements.checklist(pool, state["legal_question"])
    assert checks and all(set(rule.sources) <= available.keys() for rule in checks.values())
    assert required <= {p.issue for p in pool}
    actual = {k: available[k] for p in pool for k in p.sources}
    rebuilt = courtroom.public_rules({"legal_question": state["legal_question"]}, actual)
    assert required <= {p.issue for p in rebuilt}
    assert all(key in actual for rule in rebuilt for key in rule.sources)


def test_unsupported_topics_and_missing_authorities(corpus):
    arrest = evidence([d for d in corpus if d.metadata["document_id"] == "sc-arnesh"])
    assert not courtroom.candidate_rules(SCENARIOS["constitutional"], arrest)
    theft = evidence([d for d in corpus if d.metadata["document_id"] == "in-ipc-s378"])
    assert {r.issue for r in courtroom.candidate_rules(SCENARIOS["theft"], theft)} == {"taking"}
    assert not courtroom.candidate_rules({"legal_question": "Is a patent infringed?",
                                          "applicable_laws": ["Patents Act"]}, theft)


@pytest.fixture
def scripted_court(monkeypatch, corpus):
    state = dict(case_facts="A report disclosed a cognizable offence.", legal_question="When must police register an FIR?",
                 applicable_laws=["CrPC Section 154"], round_number=1, max_rounds=3)
    docs = [d for d in corpus if d.metadata["code"] == "LALITA"]
    for agent in (prosecution, defence):
        monkeypatch.setattr(agent, "retrieve", lambda *args, **kwargs: docs)
    marks = dict(legal_validity=8, logical_coherence=9, precedent_support=8)
    reason = dict(quality="partial", fact=1, application="supports", validity="condition_met",
                  coherence="direct", precedent="direct_support")
    traces = []
    def wire(self, schema, **kwargs):
        traces[-1].append((schema.__name__, kwargs["method"]))
        answer = {
            conditional.Reading: dict(fact=1, interpretation="No inference"),
            judge.elements.Selections: dict(findings=[dict(element=1, fact=1, status="supported")]),
            judge.elements.PremiseCheck: dict(relation="direct", excerpt="disclosed a cognizable offence"),
            courtroom.Plea: dict(issue=1, fact=1, position="supports", conclusion="Registration is required.", response="challenge",
                                application="The report disclosed a cognizable offence so registration follows."),
            courtroom.Audit: dict(supported=True, answers_question=True, assumes_missing_fact=False),
            judge.LocalEvaluation: dict(scores=dict(prosecution=marks, defence=marks), focus="facts",
                                        prosecution_gap="none", defence_gap="response"),
            judge.RoundReasons: dict(prosecution_reasons=reason, defence_reasons=reason),
            judge.LocalDecision: dict(conclusion="Because the report discloses a cognizable offence police must register it.",
                                      limitation="", decisive_round=1, supporting_round=1, accepted_side="prosecution",
                                      strongest_defence_round=1, strongest_prosecution_round=1),
        }[schema]
        return RunnableLambda(lambda prompt: schema(**answer))
    monkeypatch.setattr(llm.ChatOpenAI, "with_structured_output", wire)
    monkeypatch.setattr(llm.settings, "LLM_BASE_URL", None)
    monkeypatch.setattr(llm.settings, "GROQ_API_KEY", "offline-fake-value")
    monkeypatch.setattr(llm.settings, "GROQ_MODEL", "llama-3.3-70b-versatile")
    return state, docs, traces


def test_evaluation_registration_to_public_verdict(monkeypatch, scripted_court):
    from datetime import date
    from app.models.schemas import CaseCreate
    from app.rag import retriever
    from app.services.evaluation_trial import TrialRequest, TrialResult, conduct

    state, docs, traces = scripted_court
    case = CaseCreate(title="Legal question", jurisdiction="India", facts=state["case_facts"],
                      legal_question=state["legal_question"], applicable_laws=state["applicable_laws"])
    calls = []

    def search(query, **kwargs):
        calls.append(kwargs["as_of"])
        return docs

    monkeypatch.setattr(retriever, "retrieve", search)
    results = []
    day = date(2014, 3, 2)
    for provider, side in (("groq", "prosecution"), ("ollama", "defence")):
        traces.append([])
        monkeypatch.setattr(llm.settings, "LLM_PROVIDER", provider)
        req = TrialRequest(case=case, as_of=day, provider=provider, model="fixture",
                           affirmative=side, index_sha256="fixture")
        raw = conduct(req).model_dump_json()
        assert all(x not in raw for x in ("retrieval_query", "strategy_memory", "arguments for:"))
        result = TrialResult.model_validate_json(raw)
        assert result.status == "completed" and len(result.rounds) == 3
        assert result.rounds[0].prosecution.cited_chunks
        results.append(result)
    assert results[0].registration != results[1].registration
    assert calls == [day] * 12


def test_same_rules_over_two_transports(monkeypatch, scripted_court):
    state, _, traces = scripted_court
    results = []
    for provider, model_name in (("groq", "llama-3.3-70b-versatile"), ("ollama", None),
                                 ("groq", "openai/gpt-oss-120b")):
        monkeypatch.setattr(llm.settings, "GROQ_MODEL", model_name)
        monkeypatch.setattr(llm.settings, "LLM_PROVIDER", provider)
        traces.append([])
        results.append(create_debate_graph().invoke(state))
    assert {method for _, method in traces[0]} == {"function_calling"}
    assert {method for _, method in traces[1]} == {"json_schema"}
    assert traces[2] == traces[1]
    assert results[2]["final_verdict_details"] == results[1]["final_verdict_details"]
    assert [name for name, _ in traces[0]] == [name for name, _ in traces[1]]
    assert results[0]["final_verdict_details"] == results[1]["final_verdict_details"]
    assert results[0]["final_verdict_details"].elements[0].fact == 1
    assert results[0]["debate_history"] == results[1]["debate_history"]
    first, second, closing = results[0]["debate_history"]
    assert first.issue_record and "Challenge Defence R1" in first.defence_argument
    assert "Answer to Defence R1" in second.prosecution_argument
    assert second.evaluation.scores.prosecution.logical_coherence <= 7
    assert "Challenge Defence R3" not in closing.defence_argument
    assert not application(first.defence_argument)
    opening = first.issue_record.submissions["prosecution"]
    assert opening.application and opening.conclusion == "Registration is required."
    assert opening.premise == 1 and opening.responds_to is None
    assert opening.authorities == tuple(s.metadata["chunk_id"] for s in first.prosecution_sources)
    for row in (first, second, closing):
        reply = row.issue_record.submissions["defence"]
        assert reply.responds_to == row.issue_record.submissions["prosecution"].turn
        assert reply.response == "unanswered" and not reply.application
        assert row.evaluation.scores.defence.logical_coherence <= 5
    assert second.issue_record.submissions["prosecution"].responds_to == "Defence R1"
    assert len(results[0]["final_verdict_details"].round_impacts) == 3

@pytest.mark.parametrize("side", ["prosecution", "defence"])
@pytest.mark.parametrize("level", ["guided", "assisted", "expert"])
def test_moot_checkpoint_and_trial(monkeypatch, tmp_path, scripted_court, side, level, simulated_review):
    from fastapi.testclient import TestClient
    from app.main import app
    from app.graph import moot
    from app.services import case_service, moot_store

    state, docs, traces = scripted_court
    traces.append([])
    monkeypatch.setattr(llm.settings, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(llm.settings, "MOOT_DB", str(tmp_path / "court.sqlite3"))
    monkeypatch.setattr(moot, "retrieve", lambda *a, **kw: docs)
    client = TestClient(app)
    registration = client.post("/api/cases", json=dict(title="Test", jurisdiction="India",
        facts=state["case_facts"], legal_question=state["legal_question"],
        applicable_laws=state["applicable_laws"]))
    client.headers["X-Case-Token"] = registration.headers["X-Case-Token"]
    case = registration.json()
    url = "/api/moot"
    ticket = client.post(url, json=dict(case_id=case["case_id"], side=side, level=level)).json()
    assert ticket["session"]["level"] == level
    case_service._cases_db.pop(case["case_id"])
    token = ticket["token"]
    headers = {"X-Moot-Session": token}
    assert client.get(url, headers={"X-Moot-Session": "other"}).status_code == 404
    def move(revision, **fields):
        return client.post(url+"/advance", json=dict(revision=revision, **fields), headers=headers)
    with moot_store.checkpoint(token, 0):
        assert move(0).status_code == 409
        # Rollback is tested separately below. This no-op checkpoint consumes revision 0.
    session = client.get(url, headers=headers).json()
    draft = dict(premise=1, authority=1, application="The report disclosed a cognizable offence so registration follows.",
                 conclusion="Registration is required.")
    if level == "expert":
        draft = dict(submission=draft["application"] + " " + draft["conclusion"],
                     premises=[1], citations=[docs[0].metadata["chunk_id"]])
    with monkeypatch.context() as patch:
        def fail(*args):
            raise llm.ProviderUnavailable("secret provider trace")
        patch.setattr(moot, "advance", fail)
        failed = move(1)
        assert failed.status_code == 503 and "secret" not in failed.text
    # Each round of invalid draft probes plus a valid move represents a new minute.
    from app.services import limits
    clock = limits.monotonic()
    for revision in range(1, 11):
        clock += 61
        monkeypatch.setattr(limits, "monotonic", lambda: clock)
        human = session["next_turn"] == side
        assert move(revision, argument=None if human else draft).status_code == 422
        if human:
            for invalid in [dict(authority=999), dict(premise=999), dict(sources=[]),
                            dict(application="The report relies on Section 999 IPC.")]:
                assert move(revision, argument=draft | invalid).status_code == 422
        result = move(revision, argument=draft if human else None)
        assert result.status_code == 200, (revision, result.text, traces[-1][-5:])
        assert move(revision).status_code == 409
        session = client.get(url, headers=headers).json()
        assert result.json() == session and session["revision"] == revision+1
        assert "_memory" not in result.text and "retrieval_query" not in result.text
    assert session["next_turn"] == "complete"
    assert len(session["history"]) == len(session["verdict"]["round_impacts"]) == 3
    assert move(11).status_code == 422


def test_switch_from_local_model_to_groq(monkeypatch):
    monkeypatch.setattr(llm.settings, "LLM_PROVIDER", "groq")
    monkeypatch.setattr(llm.settings, "LLM_MODEL", "llama3:latest")
    monkeypatch.setattr(llm.settings, "GROQ_MODEL", None)
    monkeypatch.setattr(llm.settings, "GROQ_API_KEY", "offline")
    monkeypatch.setattr(llm.settings, "LLM_BASE_URL", None)
    model = llm.get_llm()
    assert isinstance(model, llm.GroqChat)
    assert model.model_name == "openai/gpt-oss-120b"
    model.with_structured_output(courtroom.Plea)
    monkeypatch.setattr(llm.settings, "LLM_BASE_URL", "http://127.0.0.1:11434/v1")
    with pytest.raises(ValueError):
        llm.get_llm()


@pytest.mark.parametrize("name,limit,claim,changed", [
    ("bail", "attribution", "The messages demonstrate a flight risk.",
     "Authorship was verified and the sender disputed the allegation."),
    ("arrest", "reasons", "The officer did not assess necessity.",
     "Police arrested without a warrant and recorded reasons for necessity."),
])
def test_missing_proof_is_not_proof_of_opposite(corpus, name, limit, claim, changed):
    from app.agents.limits import bounded_finding, record_limits, unsupported_inference
    state = SCENARIOS[name]
    facts = state["facts"].split(". ")
    rules = courtroom.candidate_rules(state, evidence(corpus))
    assert limit in record_limits(facts)
    assert unsupported_inference(claim, facts)
    assert bounded_finding(facts, rules)
    assert not bounded_finding(facts, [])
    assert not record_limits([changed])
    assert not bounded_finding([changed], rules)
    assert not unsupported_inference(claim, [changed])


def test_party_supplied_reference_cannot_appear_as_an_authority():
    facts = ["The owner appeared.", "The complaint cites IPC Section 999."]
    assert courtroom.public_fact(facts[0], facts) == facts[0]
    assert courtroom.public_fact(facts[1], facts) == "Record fact 2."
    assert courtroom.topics("Should pre-arrest bail be granted?") == {"bail"}


def test_retry_does_not_publish_invalid_drafts():
    from app.graph.nodes import private_call
    attempts = []
    def respond(state):
        attempts.append(state)
        if len(attempts) == 1:
            courtroom.Plea.model_validate({"application": "unpublished draft"})
        return {"answer": "supported"}
    assert private_call(respond, {"round_number": 1}) == {"answer": "supported"}
    assert attempts == [{"round_number": 1}] * 2


def test_factual_retry_never_queries_or_cites():
    state = dict(case_facts="The owner appeared.", legal_question="Did the owner appear?",
                 facts_only=True)
    result = courtroom.public_turn(None, state, "prosecution", None)
    assert not result["prosecution_sources"]
    assert "The owner appeared." in result["prosecution_argument"]


def test_burden_and_time_of_threat():
    from app.agents.limits import unsupported_inference
    assert unsupported_inference("This raises reasonable doubt about their innocence.", [])
    assert unsupported_inference("The accused must prove his innocence.", [])
    assert not unsupported_inference("The evidence raises reasonable doubt about guilt.", [])
    facts = ["No continuing threat is alleged."]
    assert unsupported_inference("The danger had not yet ended.", facts)
    assert unsupported_inference("The subsequent strike could have been justified.", facts)
    assert not unsupported_inference("The later blow was not necessary.", facts)
    assert not unsupported_inference("The danger had not yet ended.", ["The threat continued."])


def test_later_sale_does_not_change_initial_consent():
    from app.agents.limits import unsupported_inference
    facts = ["The owner voluntarily lent a watch.", "The borrower later sold it."]
    assert unsupported_inference("The later conversion amounts to theft at the initial taking.", facts)
    assert not unsupported_inference("The initial taking was not theft.", facts)
    assert not unsupported_inference("The initial taking was theft.", ["Permission was refused."])


def test_property_finding_requires_both_rules_and_both_facts(corpus):
    from app.agents.limits import bounded_finding
    state = SCENARIOS["theft"]
    facts = state["facts"].split(". ")
    rules = courtroom.candidate_rules(state, evidence(corpus))
    assert bounded_finding(facts, rules)
    assert not bounded_finding(facts[1:], rules)
    assert not bounded_finding(facts, [r for r in rules if r.issue != "conversion"])


def test_withdrawal_requires_agreement_and_no_new_threat(corpus):
    from app.agents.limits import bounded_finding
    state = SCENARIOS["private_defence"]
    facts = state["facts"].split(". ")
    rules = courtroom.candidate_rules(state, evidence(corpus))
    assert bounded_finding(facts, rules)
    assert not bounded_finding(facts[:-1], rules)
    assert not bounded_finding(facts[3:], rules)
    assert not bounded_finding(facts + ["The attacker returned."], rules)
    assert not bounded_finding(facts, [r for r in rules if r.issue != "duration"])
