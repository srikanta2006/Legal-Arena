import pytest

from app.services.llm import get_llm, settings
from app.rag.claims import Review
from app.agents.local import LocalArgument, Rebuttal, local_submission
from app.models.schemas import StrategyMemory, Source
from app.rag.citations import CitationError
from unittest.mock import Mock


def test_ollama_takes_precedence_over_cloud_credentials(monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(settings, "GROQ_API_KEY", "test-only")
    monkeypatch.setattr(settings, "OPENAI_API_KEY", "test-only")
    monkeypatch.setattr(settings, "LLM_BASE_URL", None)
    monkeypatch.setattr(settings, "LLM_MODEL", "llama3:latest")
    model = get_llm()
    assert model.openai_api_base == "http://127.0.0.1:11434/v1"
    assert model.openai_api_key.get_secret_value() == "ollama"
    assert model.model_name == "llama3:latest"
    model.with_structured_output(Review)


@pytest.mark.parametrize("url", ["https://example.org/v1", "http://localhost@example.org/v1"])
def test_ollama_refuses_remote_endpoint(monkeypatch, url):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "ollama")
    monkeypatch.setattr(settings, "LLM_BASE_URL", url)
    with pytest.raises(ValueError, match="local HTTP"):
        get_llm()


def test_local_rebuttal_rejects_echo_and_invalid_source():
    model = Mock()
    state = {"case_facts": "A report was filed.", "legal_question": "Was the report investigated?",
             "prosecution_argument": "The report required investigation.", "round_number": 2}
    allowed = {"a": Source(document_id="a", case_name="fixture", citation="fixture",
                           relevant_text="The report required investigation.")}
    model.with_structured_output.return_value.invoke.return_value = Rebuttal(
        relation="agreement", argument=state["prosecution_argument"])
    with pytest.raises(CitationError):
        local_submission(model, state, "defence", StrategyMemory(), allowed)
    model.with_structured_output.return_value.invoke.return_value = LocalArgument(
        argument="Another point.", source_number=99)
    with pytest.raises(CitationError):
        local_submission(model, state, "prosecution", StrategyMemory(), allowed)


def test_scoring_excludes_prior_assessments_and_unrelated_passages():
    import json
    from langchain_core.runnables import RunnableLambda
    from app.agents.judge import _local_evaluation, LocalEvaluation, RoundReasons

    prompts = []
    def score(prompt):
        prompts.append(prompt.to_messages()[-1].content)
        marks = dict(legal_validity=7, logical_coherence=6, precedent_support=8)
        reasons = dict(quality="opening", fact=1, application="secondary", validity="secondary_issue", coherence="direct", precedent="direct_support")
        if len(prompts) == 2:
            return RoundReasons(prosecution_reasons=reasons, defence_reasons=reasons)
        return LocalEvaluation(scores=dict(prosecution=marks, defence=marks), focus="rebuttal",
                               prosecution_gap="condition", defence_gap="application")

    model = Mock()
    model.with_structured_output.return_value = RunnableLambda(score)
    current = dict(round=2, prosecution=dict(argument="new argument", cited_chunks=["a"]),
                   defence=dict(argument="new response", cited_chunks=[]))
    transcript = json.dumps([{"evaluation": "old score"}, current])
    state = dict(case_facts="facts", legal_question="issue", round_number=2, max_rounds=3)
    result = _local_evaluation(model, state, transcript, {
        "a": Mock(relevant_text="current passage"), "b": Mock(relevant_text="old passage")})
    assert len(prompts) == 2 and all("old score" not in p and "old passage" not in p for p in prompts)
    assert all(x in prompts[0] for x in ("new argument", "new response", "current passage"))
    assert "conditions" in result.observations and "facts" in result.observations
    assert result.observations.count("record — facts") == 2
    assert result.observations.count("related issue. It leaves") == 2
    assert result.observations.count("implicit") == 2
    assert "no authority was supplied" in result.observations
    assert "tie the cited passage" in result.observations
    assert result.scores.defence.precedent_support == 0
    assert result.scores.defence.legal_validity == 4
    for label in ("Validity 7/10", "Validity 4/10", "Precedent 8/10", "Precedent 0/10"):
        assert result.observations.count(label) == 1
    for label in ("Coherence 6/10", "addresses a related issue"):
        assert result.observations.count(label) == 2


def test_public_challenge_is_extractive():
    from app.agents.local import Challenge, challenge_opponent
    model = Mock()
    state = dict(case_facts="facts", legal_question="issue", defence_memory="private")
    assert challenge_opponent(model, state, "prosecution", "Opening.") == "Opening."
    state["used_topics"] = ["threshold"]
    state["defence_argument"] = "Consider the written report."
    for phrase in ("written report", "invented authority"):
        model.with_structured_output.return_value.invoke.return_value = Challenge(
            phrase=phrase, issue="threshold")
        text = challenge_opponent(model, state, "prosecution", "Response.")
        assert "— threshold" not in text
        assert "Defence," in text and "written report" in text and text.endswith("?")
        assert "invented" not in text and "private" not in str(model.mock_calls)


def test_challenge_chain_across_rounds_and_final_close():
    from app.agents.local import Answer, Challenge, challenge_opponent
    from app.rag.citations import CitationError
    model = Mock()
    challenge = Challenge(phrase="written report", issue="scope")
    answer = Answer(position="qualify", fact=2)
    invoke = model.with_structured_output.return_value.invoke
    invoke.side_effect = [challenge, answer, challenge, answer]
    state = dict(case_facts="First fact. Second fact.", legal_question="Issue?",
                 round_number=1, max_rounds=2, prosecution_argument="A written report exists.")
    state["defence_argument"] = challenge_opponent(model, state, "defence", "A written report matters.")
    state["round_number"] = 2
    reply = challenge_opponent(model, state, "prosecution", "A written report was received.")
    assert "Answer to Defence R1" in reply and "Second fact." in reply
    assert "Challenge Prosecution R2" in reply
    state["prosecution_argument"] = reply
    closing = challenge_opponent(model, state, "defence", "Closing.")
    assert "Answer to Prosecution R2" in closing and "Challenge " not in closing
    state["round_number"] = 3
    with pytest.raises(CitationError):
        challenge_opponent(model, state, "prosecution", "Stale.")
    state["round_number"] = 2
    invoke.side_effect = [Answer(position="maintain", fact=3)]
    with pytest.raises(CitationError):
        challenge_opponent(model, state, "defence", "Bad fact.")


@pytest.mark.parametrize("negation, expected", [("", "Yes, I rely"), ("does not ", "I do not claim")])
def test_stipulated_condition_in_answer(negation, expected):
    from app.agents.local import Answer, QUESTIONS, answer_challenge
    model = Mock()
    model.with_structured_output.return_value.invoke.return_value = Answer(
        position="qualify" if not negation else "maintain", fact=1)
    state = dict(case_facts="The written report discloses a cognizable offence.",
                 legal_question="What follows?", round_number=2)
    target = ("Opponent.\n\nChallenge Defence R1 — threshold\n"
              f"Point challenged — If information {negation}disclose a cognizable offence, proceed.\n"
              "Prosecution, " + QUESTIONS["threshold"])
    assert expected in answer_challenge(model, state, "defence", target, "Point.")


def test_condition_fact_requires_unique_predicate():
    from app.agents.local import condition_fact
    point = "If the information does not disclose a cognizable offence, consider the exception."
    fact = "The report disclosed a cognizable offence."
    assert condition_fact(point, ["Police took no action.", fact]) == (fact, True)
    assert condition_fact(point, [fact, "Another report disclosed a cognizable offence."]) is None
    assert condition_fact(point, ["Police took no action."]) is None


def test_application_rejects_unsupported_and_duplicate_reasons(monkeypatch):
    from app.agents import local
    from app.rag.claims import UnsupportedClaim
    model = Mock()
    text = "The missing signature leaves the written complaint open to challenge."
    model.with_structured_output.return_value.invoke.return_value = local.Application(reason=text)
    payload = {"fact": "The signature is missing.", "my_verified_point": "The complaint was written."}
    state = dict(case_facts="facts", legal_question="issue")
    source = Mock(relevant_text="The complaint was written.")
    review = Mock(side_effect=UnsupportedClaim())
    monkeypatch.setattr(local, "verify_claims", review)
    assert local.grounded_reason(model, state, payload, [source]) is None
    assert review.call_count == 2
    state["prior_applications"] = [text]
    assert local.grounded_reason(model, state, payload, [source]) is None
    assert review.call_count == 2


def test_bare_reply_cannot_get_full_credit():
    import json
    from langchain_core.runnables import RunnableLambda
    from app.agents.judge import _local_evaluation, LocalEvaluation, RoundReasons
    marks = dict(legal_validity=8, logical_coherence=10, precedent_support=8)
    reasons = dict(quality="full", fact=1, application="supports", validity="condition_met",
                   coherence="direct", precedent="direct_support")
    scores = LocalEvaluation(scores=dict(prosecution=marks, defence=marks), focus="facts",
                             prosecution_gap="none", defence_gap="none")
    feedback = RoundReasons(prosecution_reasons=reasons, defence_reasons=reasons)
    model = Mock()
    model.with_structured_output.side_effect = [
        RunnableLambda(lambda _: scores), RunnableLambda(lambda _: feedback)]
    reply = "Submission.\n\nAnswer to Defence R1 — Why?\nYes. My factual basis — Record."
    current = dict(round=2, prosecution=dict(argument=reply, cited_chunks=["a"]),
                   defence=dict(argument="Opening.", cited_chunks=["a"]))
    state = dict(case_facts="Record.", legal_question="issue", round_number=2, max_rounds=3)
    result = _local_evaluation(model, state, json.dumps([current]), {"a": Mock(relevant_text="passage")})
    assert result.scores.prosecution.logical_coherence == 7
    assert result.scores.defence.logical_coherence == 10
    assert "Response quality — partial" in result.observations


def test_reply_distinguishes_challenged_exception_and_time_limit():
    from app.agents.local import Answer, QUESTIONS, answer_challenge
    model = Mock()
    model.with_structured_output.return_value.invoke.return_value = Answer(position="maintain", fact=1)
    state = dict(case_facts="The report disclosed a cognizable offence.", legal_question="Why?", round_number=2)
    def challenge(issue):
        return (f"Opposition.\n\nChallenge Prosecution R2 — {issue}\n"
                "Point challenged — If information does not disclose a cognizable offence, consider inquiry.\n"
                "Defence, " + QUESTIONS[issue])
    answer = answer_challenge(model, state, "prosecution", challenge("relevance"),
                              "The decision depends on circumstances.", [Mock()])
    assert "only qualifies" in answer and "hypothetical" in answer
    answer = answer_challenge(model, state, "prosecution", challenge("conflict"),
                              "The inquiry is time bound.", [Mock()])
    assert "I accept" in answer and "duration alone" in answer


def test_compact_reference_round_trip():
    from app.agents.local import expand_fact_references
    from app.rag.citations import CitationError
    state = dict(case_facts="Fact one. Fact two.")
    compact = "Yes. My factual basis — Record fact 2.\nApplication — New point."
    assert expand_fact_references(compact, state) == compact.replace("Record fact 2.", "Fact two.")
    with pytest.raises(CitationError):
        expand_fact_references(compact.replace("2.", "3."), state)
