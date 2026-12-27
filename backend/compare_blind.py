"""Measure both saved sets identically, without sending transcripts to a provider."""
import argparse
import hashlib
import json
from pathlib import Path

from app.agents.progression import SIMILAR, application, cosine, encoder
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


def compare(manifest, before, after):
    cases = json.loads(manifest.read_text(encoding="utf8"))
    results = dict(manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(),
                   cosine_threshold=SIMILAR, cases=cases)
    for label, folder in (("before", before), ("after", after)):
        trials = {}
        for name in cases:
            record = summarize(folder / (name + ".jsonl"))
            trials[name] = dict(metrics=metrics(record), record=record)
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
