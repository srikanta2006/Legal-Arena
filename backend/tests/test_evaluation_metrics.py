from datetime import date, datetime, timezone
from types import SimpleNamespace
from uuid import uuid4
import json

import pytest
from pydantic import ValidationError

from audit_benchmark import REPORT
from evaluate import Checkpoint, save, sha
from evaluation_metrics import (ArgumentReview, CitationReview, Merits, Pair, citation_counts,
                                citation_summary, outcome, retrieval, stability)
from score_evaluation import local_grade, score, validate_grades

DAY = date(2020, 1, 1)


def doc(name):
    return SimpleNamespace(metadata=dict(document_id=name, year=2000), page_content="exact passage")


def test_deduplicated_top_five_and_empty_set():
    docs = {k: doc(k[0]) for k in ("a1", "a2", "b", "c", "d", "e", "f")}
    result = retrieval(list(docs), docs, {"a", "e", "f"}, {"f"})
    assert result["precision_at_5"] == 2/5
    assert result["recall_at_5"] == 2/3
    assert not result["target_at_5"] and result["target_exposed"]
    assert retrieval(["a1"], docs, {"a"}, set())["precision_at_5"] == 0.2
    assert retrieval([], docs, set(), set())["recall_at_5"] is None


def test_claim_level_verification():
    def pair(n, support="supported", version="applicable"):
        return Pair(slot=n, claim="claim", support=support, version=version, excerpt="exact passage")
    source = [doc("a")]
    slots = [source, None, [], source, source]
    review = CitationReview(pairs=[pair(1), pair(2), pair(3), pair(4, "misapplied"),
                                   pair(5, version="wrong")], uncited=["other"])
    counts = citation_counts("claim and other", slots, review, DAY)
    assert citation_summary(counts)["correctness"] == 0.2
    for key in ("fabricated", "misapplied", "unretrieved", "wrong_version", "uncited"):
        assert counts[key] == 1
    review.pairs[0].excerpt = "invented"
    with pytest.raises(ValueError):
        citation_counts("claim and other", slots, review, DAY)
    for pairs, sources in [([], []), ([pair(1, "uncertain")], [source])]:
        review = CitationReview(pairs=pairs, uncited=[])
        assert citation_summary(citation_counts("claim", sources, review, DAY))["correctness"] is None


def test_correct_answer_with_material_error_or_missing_point():
    merits = Merits(points=[True, True], critical_error=False, contradictory_order=False,
                    pairs=[], uncited=[])
    assert outcome("no", "no", merits, 2) == (True, True)
    for change in [dict(critical_error=True), dict(contradictory_order=True), dict(points=[False, True])]:
        assert outcome("no", "no", merits.model_copy(update=change), 2) == (True, False)
    assert outcome("ambiguous", "no", merits, 2) == (False, False)
    assert outcome("pending_review", "no", None, 2) == (None, None)
    with pytest.raises(ValidationError):
        ArgumentReview(rubric={"issue": 3}, pairs=[], uncited=[])


@pytest.mark.parametrize("values,expected", [
    (["yes", "yes", "yes", "yes"], (True, False)),
    (["no", "yes", "no", "yes"], (False, True)),
    (["no", "missing", "no", "abstained"], (None, None)),
])
def test_same_proposition_after_swap(values, expected):
    assert stability(dict(zip(["r1", "r2", "r3", "swap"], values))) == expected


def make_run(folder):
    audit = json.loads(REPORT.read_bytes())
    jobs = [f"{case}-{tag}" for case in ("LA-001", "LA-002") for tag in ("r1", "r2", "r3", "swap")]
    path = folder / "plan.json"
    save(path, dict(provider="ollama", model="hidden-model", split="development", jobs=jobs,
                    primary="r1", repeats=3, swap=True, rounds=3,
                    index_sha256=audit["index_sha256"], audit_sha256=sha(REPORT),
                    manifest_sha256=audit["manifest_sha256"]))
    marks = dict(legal_validity=10, logical_coherence=10, precedent_support=10)
    evaluation = dict(scores=dict(prosecution=marks, defence=marks), observations="text")
    turns = {side: dict(argument=side + " argument", cited_chunks=[],
                        retrieved_chunks=["in-crpc-s154:chunk:0"]) for side in ("prosecution", "defence")}
    for job in jobs[:5]:
        verdict = dict(verdict="yes" if job.endswith("swap") else "no", legal_reasoning="grounds",
                       strongest_prosecution="text", strongest_defence="text", decisive_issue="issue",
                       what_turned_the_case="text", decisive_round=1,
                       round_impacts=[dict(round_number=i, impact="text") for i in (1, 2, 3)])
        result = dict(status="completed", registration=uuid4(), verdict=verdict,
                      rounds=[dict(number=i, evaluation=evaluation, **turns) for i in (1, 2, 3)])
        if job.startswith("LA-002"):
            result = dict(status="timeout", error="deadline")
        checkpoint = Checkpoint(job=job, plan_hash=sha(path), result=result, elapsed_seconds=1,
                                finished_at=datetime.now(timezone.utc))
        save(folder / (job + ".json"), checkpoint.model_dump(mode="json"))


def test_scoring_sealed_trials_and_disagreement(tmp_path):
    make_run(tmp_path)
    report, packets = score(tmp_path)
    assert report["metrics"]["verdict_accuracy"]["rate"] is None
    grades = {}
    for key, packet in packets.items():
        assert "hidden-model" not in str(packet) and "prosecution" not in str(packet)
        if packet["kind"] == "answer":
            assert "required_points" not in packet
            grades[key] = dict(answer=packet["verdict"])
        elif packet["kind"] == "merits":
            grades[key] = dict(points=[True, True], critical_error=False, contradictory_order=False,
                               pairs=[], uncited=[])
        else:
            grades[key] = dict(rubric=dict(issue=1, rule_support=0, application=1, engagement=1,
                                          conclusion=1), pairs=[], uncited=[])
    report, _ = score(tmp_path, [grades])
    metrics = report["metrics"]
    assert metrics["verdict_accuracy"]["rate"] == 0.5
    assert metrics["substantive_agreement"]["rate"] == 0.5
    assert metrics["argument_quality"]["mean_out_of_10"] == 4
    assert metrics["retrieval_relevance"]["recall_at_5"] == 1
    assert metrics["citation_correctness"]["correctness"] is None
    assert metrics["judge_consistency"]["rate"] == 0.5
    assert metrics["adversarial_fairness"]["flip_rate"] == 1
    assert metrics["adversarial_fairness"]["both_favor_prosecution"] == 0
    identity = next(k for k, p in packets.items() if p["kind"] == "argument")
    other = dict(grades[identity], rubric=grades[identity]["rubric"] | {"issue": 2})
    disputed, _ = score(tmp_path, [grades, {identity: other}])
    assert disputed["disagreements"] == [identity]
    assert disputed["metrics"]["argument_quality"]["mean_out_of_10"] is None
    answer_id = next(k for k, p in packets.items() if p["kind"] == "answer" and p["verdict"] == "no")
    disputed, _ = score(tmp_path, [grades, {answer_id: {"answer": "yes"}}])
    assert disputed["disagreements"] == [answer_id]
    assert disputed["metrics"]["judge_consistency"]["rate"] is None
    with pytest.raises(ValueError):
        score(tmp_path, [{"stale": {}}])
    path = tmp_path / "plan.json"
    save(path, json.loads(path.read_bytes()) | {"index_sha256": "other"})
    with pytest.raises(ValueError):
        score(tmp_path)


def test_local_reviewer_can_only_select_real_sentences():
    packet = dict(kind="argument", submission="First. Second claim.",
                  citations=[[dict(text="First sentence. Actual support.")]])

    class Model:
        index = 2

        def with_structured_output(self, schema):
            def invoke(messages):
                return schema(rubric=dict(issue=2, rule_support=2, application=1,
                                          engagement=0, conclusion=1), uncited=[],
                              pairs=[dict(slot=1, claim=2, support="supported",
                                          version="applicable", excerpt=self.index)])
            return SimpleNamespace(invoke=invoke)

    model = Model()
    review = local_grade(model, packet)
    validate_grades(packet, review)
    assert review.pairs[0].claim == "Second claim."
    assert review.pairs[0].excerpt == "Actual support."
    model.index = 3
    with pytest.raises(KeyError):
        local_grade(model, packet)
