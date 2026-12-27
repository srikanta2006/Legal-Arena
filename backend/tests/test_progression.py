from types import SimpleNamespace
from unittest.mock import Mock

from app.agents import progression as p


def test_semantic_comparison_keeps_negations_for_review(monkeypatch):
    model = Mock()
    model.embed_documents.return_value = [[1., 0.], [.99, .05], [.99, .05], [0., 1.], [1., 0.]]
    monkeypatch.setattr(p, "encoder", lambda: model)
    result = p.compare(["Recording is obligatory.", "Recording is not required.", "A separate issue.",
                        "Registration is mandatory!"], {2: "Registration is mandatory."})
    assert [x.status for x in result] == ["similar", "review", "distinct", "repeat"]
    assert result[0].prior_round == 2
    assert p.compare(["First statement."], {})[0].status == "opening"


def test_progression_branches_and_closes_without_scores(monkeypatch):
    model = Mock()
    model.embed_documents.side_effect = lambda texts: [[float(i), 1.] for i in range(len(texts))]
    monkeypatch.setattr(p, "encoder", lambda: model)
    state = dict(round_number=1, max_rounds=3, prosecution_argument="Duty.", defence_argument="Exception.")
    gaps = {"prosecution": "none", "defence": "condition"}
    assert "exception" in p.progress(state, ["Assume disclosure."], gaps).next_question
    facts = ["Parent says yes.", "Officer says no."]
    record = p.progress(state, facts, gaps)
    assert record.contested == [1, 2] and "competing" in record.next_question
    state.update(round_number=2, debate_history=[SimpleNamespace(
        round_number=1, prosecution_argument="Duty.", defence_argument="Exception.")],
        prosecution_argument="Other point.\n\nAnswer to Defence R1\nApplication — New application.",
        defence_argument="Later point.\n\nAnswer to Prosecution R2\nIt only qualifies the answer.")
    record = p.progress(state, facts, gaps)
    assert record.concessions == ["Defence R2"]
    assert record.applications["prosecution"].prior_round == 1
    assert "both accounts" in record.next_question
    state["round_number"] = 3
    assert p.progress(state, facts, gaps).next_question is None
    assert all("Answer to" not in text for call in model.embed_documents.call_args_list for text in call.args[0])


def test_recycled_point_requires_new_premise(monkeypatch):
    model = Mock()
    model.embed_documents.return_value = [[1., 0.], [1., 0.]]
    monkeypatch.setattr(p, "encoder", lambda: model)
    old = SimpleNamespace(round_number=1, prosecution_argument="Point.", defence_argument="Response.")
    state = dict(round_number=2, max_rounds=3, prosecution_argument="Point.", defence_argument="Response.",
                 debate_history=[old])
    record = p.progress(state, ["Fact."], {})
    assert record.novelty["prosecution"].status == "repeat"
    assert "missing premise" in record.next_question


def test_resolution_requires_independent_support():
    from app.agents import judge
    from langchain_core.runnables import RunnableLambda

    facts = ["The parent says the report alleged force.", "The officer says the report was silent.",
             "The original report is missing.", "An independent recording establishes the allegation."]
    issue = SimpleNamespace(contested=p.fact_roles(facts)[1], evidence_gaps=p.missing_evidence(facts))
    assert issue.contested == [1, 2] and issue.evidence_gaps == [3]
    state = dict(case_facts=" ".join(facts), legal_question="What was reported?")
    model = Mock()
    for index in [0, 1, 2, 3, 4, 5]:
        model.with_structured_output.return_value = RunnableLambda(
            lambda _: judge.Resolution(depends_on_conflict=True, independent_fact=index))
        assert judge.unresolved_record(model, state, issue) == (index != 4)
    model.with_structured_output.return_value = RunnableLambda(
        lambda _: judge.Resolution(depends_on_conflict=False, independent_fact=0))
    assert not judge.unresolved_record(model, state, issue)
    assert not judge.unresolved_record(model, state, None)


def test_contested_reply_can_select_only_attributed_accounts(monkeypatch):
    from app.agents import local

    state = dict(case_facts="A report is missing. P says yes. D says no.",
                 agenda={"contested": [2, 3]}, legal_question="Did it happen?",
                 round_number=2, max_rounds=3)
    challenge = ("Earlier submission.\n\nChallenge Prosecution R2 — threshold\n"
                 "Point challenged — the initial report\nDefence, " + local.QUESTIONS["threshold"])
    llm = Mock()
    llm.with_structured_output.return_value.invoke.return_value = local.Answer(position="qualify", fact=3)
    monkeypatch.setattr(local, "grounded_reason", Mock(side_effect=AssertionError))
    answer = local.answer_challenge(llm, state, "prosecution", challenge,
                                    "The diary could identify the entry.", [Mock()])
    schema = llm.with_structured_output.call_args.args[0].model_json_schema()
    assert schema["properties"]["fact"]["enum"] == [2, 3]
    assert "D says no." in answer and "duty to record" in answer


    answer = local.answer_challenge(llm, state, "prosecution", challenge,
                                    "The rule has a condition.", [Mock()])
    assert "cannot establish which account" in answer


def test_explicit_absence_of_proof_and_mutual_qualification():
    from app.agents.judge import unresolved_record
    facts = ["A says yes.", "B says no.", "There is no independent evidence of the contents."]
    issue = SimpleNamespace(contested=[1, 2], evidence_gaps=[3],
                            concessions=["Prosecution R2", "Defence R3"])
    model = Mock()
    assert unresolved_record(model, {"case_facts": " ".join(facts)}, issue)
    model.with_structured_output.assert_not_called()
