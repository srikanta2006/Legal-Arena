"""Measure both saved sets identically, without sending transcripts to a provider."""
import argparse
import hashlib
import json
from pathlib import Path

from app.agents.progression import SIMILAR, application, cosine, encoder
from app.agents.local import case_sentences
from app.models.issues import ElementFinding, Submission
from benchmark_scenarios import summarize


def metrics(record):
    entries = record["submissions"]
    applied = [(item["label"], application(item["public_text"])) for item in entries
               if application(item["public_text"])]
    vectors = encoder().embed_documents([text for _, text in applied]) if len(applied) > 1 else []
    matches = []
    for i, vector in enumerate(vectors):
        for j in range(i):
            score = cosine(vector, vectors[j])
            if score >= SIMILAR:
                matches.append([applied[j][0], applied[i][0], round(float(score), 4)])
    replies = [x["public_text"] for x in entries if "\n\nAnswer to " in x["public_text"]]
    return dict(completed=int(record["status"] == "completed"), rounds=len(record["rounds"]),
                submissions=len(entries), sourced=sum(bool(x["sources"]) for x in entries),
                applications=len(applied), replies=len(replies),
                applied_replies=sum(bool(application(text)) for text in replies),
                application_pairs=len(applied)*(len(applied)-1)//2,
                similar_pairs=len(matches), matches=matches,
                repeated_openings=len(record["cross_speaker_reuse"]))


def trace_metrics(record, scenario):
    """Check traces against the actual published turns, independently of the model's assessment."""
    facts = case_sentences({"case_facts": scenario["facts"]})
    prior = None
    pairs = set()
    totals = dict(traced=0, linked=0, linked_applications=0, repeated_premises=0,
                  conditional_applications=0, conditional_replies=0)
    for index, row in enumerate(record["rounds"]):
        items = (row.get("issues") or {}).get("submissions", {})
        if not items:
            continue
        for offset, side in enumerate(("prosecution", "defence")):
            item = Submission.model_validate(items[side])
            turn = record["submissions"][2*index + offset]
            text = turn["public_text"]
            if (item.turn != f"{side.title()} R{index+1}" or item.premise > len(facts)
                    or item.authorities != tuple(src["chunk_id"] for src in turn["sources"])
                    or item.rule not in text or item.conclusion not in text
                    or (item.application or "") != application(text)
                    or not any(" My factual basis — " + fact in text for fact in (
                        facts[item.premise-1], f"Record fact {item.premise}."))):
                raise ValueError(f"Invalid public grounding in {item.turn}")
            if prior:
                if (item.responds_to, item.opposing_premise) != (prior.turn, prior.premise):
                    raise ValueError(f"Broken counterpoint at {item.turn}")
                totals["linked"] += 1
                totals["linked_applications"] += int(bool(item.application))
            if item.hypothesis:
                if not item.application or not item.application.startswith(f"If {item.hypothesis}, then "):
                    raise ValueError(f"Unmarked conditional at {item.turn}")
                totals["conditional_applications"] += 1
                totals["conditional_replies"] += int("\n\nAnswer to " in text)
            totals["traced"] += 1
            pair = (item.issue, item.premise)
            totals["repeated_premises"] += int(pair in pairs)
            pairs.add(pair)
            prior = item
    published = {s["chunk_id"] for turn in record["submissions"] for s in turn["sources"]}
    elements = (record.get("verdict") or {}).get("elements", [])
    for raw in elements:
        finding = ElementFinding.model_validate(raw)
        if (not set(finding.authorities) <= published
                or any(not 1 <= i <= len(facts) for i in finding.context)
                or (finding.fact is not None and finding.fact > len(facts))
                or (finding.status in {"supported", "contradicted"} and not finding.fact)):
            raise ValueError(f"Untraceable element: {finding.condition}")
    totals["elements"] = len(elements)
    totals["verified_conditions"] = sum(item["status"] == "supported" for item in elements)
    return totals


def compare(manifest, before, after):
    cases = json.loads(manifest.read_text(encoding="utf8"))
    results = dict(manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
                   cosine_threshold=SIMILAR, cases=cases)
    for label, folder in (("before", before), ("after", after)):
        trials = {}
        for name in cases:
            record = summarize(folder / (name + ".jsonl"))
            trials[name] = dict(metrics={**metrics(record), **trace_metrics(record, cases[name])}, record=record)
        totals = {key: sum(t["metrics"][key] for t in trials.values())
                  for key in next(iter(trials.values()))["metrics"] if key != "matches"}
        results[label] = dict(totals=totals, trials=trials)
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for field in ("manifest", "before", "after", "output"):
        parser.add_argument(field, type=Path)
    args = parser.parse_args()
    result = compare(args.manifest, args.before, args.after)
    for label in ("before", "after"):
        print(label, result[label]["totals"])
        for name, trial in result[label]["trials"].items():
            print(name, trial["metrics"])
    with args.output.open("x", encoding="utf8") as out:
        json.dump(result, out, ensure_ascii=False, indent=2)
