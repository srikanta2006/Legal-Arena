"""Independent calibration records. No registered trial or benchmark answer is used."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

from evaluate import RUNS, save, sha
from score_evaluation import SCHEMAS, local_reviews, validate_grades

ROOT = RUNS / "_calibration"


def fixtures():
    # Both polarities use the same conclusion. The expected label never enters a packet.
    rows = []
    for facts, statement, positive, negative in [
        ("The form was filed before noon.", "The filing was timely.",
         "Was the filing on time?", "Was the deadline missed?"),
        ("The envelope is sealed.", "Opening requires written permission.",
         "Is written permission required?", "May the envelope be opened without written permission?"),
        ("The panel postponed its decision.", "The panel did not decide the dispute.",
         "Does the dispute remain undecided?", "Did the panel resolve the dispute?"),
    ]:
        for question, expected in ((positive, "yes"), (negative, "no")):
            rows.append((dict(kind="answer", question=question, facts=facts, verdict=statement,
                              grounds=statement), dict(answer=expected)))
    for statement in ("The record is insufficient to decide.", "The request is both allowed and refused."):
        rows.append((dict(kind="answer", question="Was the request granted?", facts="A request was made.",
                          verdict=statement, grounds=statement), dict(answer="ambiguous")))

    rule = "An entry counts if and only if it arrives before noon."
    shared = dict(question="Does the entry count?", facts="The entry arrived at eleven in the morning.",
                  as_of="2020-01-01", citations=[[dict(text=rule, citation="Fictional exercise rule",
                  edition="Stipulated for this exercise", date=None)]])
    for good in (True, False):
        text = ("The objection concerns timing. An entry counts if and only if it arrives before noon. Eleven is before noon, "
                "so this entry counts despite the objection." if good else "Late entries always count.")
        rows.append((dict(shared, kind="argument", round=2, opponent="I object that it was late.",
                          submission=text), dict(total=10 if good else 1,
                                                 support="supported" if good else "misapplied")))
        rows.append((dict(shared, kind="merits", ruling=text,
                          required_points=["The cutoff is noon.", "The entry arrived before the cutoff."],
                          critical_error="Treating late entries as eligible.",
                          actual_order="The entry counts."),
                     dict(points=[good, good], critical_error=not good, contradictory_order=False,
                          support="supported" if good else "misapplied")))
    return {sha256(json.dumps(p, sort_keys=True).encode()).hexdigest(): (p, expected)
            for p, expected in rows}


def identity(model):
    files = [Path(__file__), Path(__file__).with_name("score_evaluation.py"),
             Path(__file__).with_name("evaluation_metrics.py")]
    return sha256((model + "".join(sha(p) for p in files)).encode()).hexdigest()


def assess(forms):
    records = fixtures()
    if set(forms) - records.keys():
        raise ValueError("Unknown calibration task")
    counts, matrix, failed = Counter(), Counter(), []
    for key, (packet, expected) in records.items():
        kind = packet["kind"]
        counts[kind + "_assigned"] += 1
        try:
            grade = SCHEMAS[kind].model_validate(forms[key])
            if kind == "answer":
                matrix[expected["answer"] + "/" + grade.answer] += 1
                ok = grade.answer == expected["answer"]
            else:
                validate_grades(packet, grade)
                ok = bool(grade.pairs) and all(p.support == expected["support"] for p in grade.pairs)
                if kind == "argument":
                    ok = ok and abs(sum(grade.rubric.model_dump().values()) - expected["total"]) <= 2
                else:
                    ok = ok and all(getattr(grade, field) == expected[field]
                                    for field in ("points", "critical_error", "contradictory_order"))
        except (ValueError, KeyError, TypeError):
            ok = False
            counts["missing_or_invalid"] += 1
        if ok:
            counts[kind + "_passed"] += 1
        else:
            failed.append(key)
    return dict(assigned=len(records), passed=len(records)-len(failed), eligible=not failed,
                failed=failed, counts=dict(counts), expected_vs_observed=dict(matrix))


def approved(model):
    folder = ROOT / identity(model)
    path = folder / "grades.json"
    record = folder / "calibration.json"
    if not path.is_file() or not record.is_file():
        return False
    calibration = json.loads(record.read_bytes())
    return (calibration.get("reviewer") == model and calibration.get("revision") == identity(model)
            and calibration.get("grades_sha256") == sha(path)
            and assess(json.loads(path.read_bytes()))["eligible"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--export", type=Path)
    source.add_argument("--review", type=Path)
    source.add_argument("--ollama-review")
    args = parser.parse_args()
    packets = dict(sorted((k, p) for k, (p, _) in fixtures().items()))
    if args.export:
        args.export.mkdir(parents=True, exist_ok=False)
        save(args.export / "packets.json", packets)
        save(args.export / "schemas.json", {k: v.model_json_schema() for k, v in SCHEMAS.items()})
        return 0
    model = args.ollama_review
    folder = ROOT / (identity(model) if model else sha(args.review))
    folder.mkdir(parents=True, exist_ok=True)
    forms = (local_reviews(packets, folder / "grades.json", model) if model
             else json.loads(args.review.read_bytes()))
    result = dict(assess(forms), reviewer=model or "supplied", revision=identity(model or "supplied"))
    if model and (folder / "grades.json").exists():
        result["grades_sha256"] = sha(folder / "grades.json")
    save(folder / "calibration.json", result)
    print(json.dumps(result, indent=2))
    return int(not result["eligible"])


if __name__ == "__main__":
    raise SystemExit(main())
