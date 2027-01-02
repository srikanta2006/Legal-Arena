"""From backend, snapshot mechanical metrics. Never call an inference provider."""
import argparse
import csv
import json
import sys
import zipfile
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend"))
from evaluate import RUNS, schedule, fingerprint, sha
from score_evaluation import publish

REV = "082c3f51f49e31d8f137a7fe7d2fec668bf84e41"
CODE = "dfca41441cdfbd8442f0b590dc09fbabc8cc6ab1a23ea2ba2c2f0b44a0c03368"
MODELS = {"ollama": "llama3:latest", "groq": "openai/gpt-oss-120b"}


def snapshot():
    if fingerprint() != CODE:
        raise ValueError("Frozen runner or application changed")
    plans, rows, summary = {}, [], []
    blind = {k: {} for k in ("answer", "argument", "merits")}
    guide = None
    for provider, model in MODELS.items():
        for split in ("development", "holdout"):
            name = f"research3-{provider}-{split}"
            folder = RUNS/name
            opts = argparse.Namespace(provider=provider, model=model, split=split,
                                      case=None, repeats=1, swap=False, timeout=1800)
            plan, jobs = schedule(opts)
            plans[name] = plan
            cases, seals, packets = {}, {}, 0
            if (folder/"plan.json").exists():
                if json.loads((folder/"plan.json").read_bytes()) != plan:
                    raise ValueError(name)
                metrics = publish(folder)
                cases = {c["case_id"]: c for c in metrics["cases"]}
                seals = metrics["checkpoints"]
                packets = metrics["review_packets"]
                guide = json.loads((folder/"review-guide.json").read_bytes())
                for token, packet in json.loads((folder/"review-packets.json").read_bytes()).items():
                    blind[packet["kind"]][token] = packet
            counts = Counter()
            for job in jobs:
                key = job.removesuffix("-r1")
                item = cases.get(key, {})
                status = item.get("status", "missing")
                counts[status] += 1
                path = folder/(job+".json")
                entry = {}
                if job in seals:
                    if sha(path) != seals[job]:
                        raise ValueError(job)
                    entry = json.loads(path.read_bytes())
                if status not in {"completed", "abstained"}:
                    item = {}
                rows.append(dict(provider=provider, split=split, case=key, status=status,
                                 error=entry.get("result", {}).get("error"),
                                 seconds=entry.get("elapsed_seconds"), turns=len(item.get("turns", [])),
                                 recall=item.get("recall_at_5"), precision=item.get("precision_at_5"),
                                 exposed=item.get("target_exposed"), quote=item.get("target_quote_exposed"),
                                 citation_slots=item["citations"]["counts"].get("slots", 0) if item else None,
                                 unknown=len(item["unknown_chunks"]) if item else None,
                                 outside=len(item["out_of_bounds"]) if item else None, checkpoint=seals.get(job)))
            group = rows[-len(jobs):]
            scored = [r for r in group if r["recall"] is not None]
            def avg(k):
                return round(sum(r[k] for r in scored)/len(scored), 5) if scored else None
            summary.append(dict(provider=provider, split=split, assigned=len(jobs),
                                **{k:counts[k] for k in ("completed","abstained","failed","timeout","missing")},
                                scored=len(scored), recall=avg("recall"), precision=avg("precision"),
                                packets=packets))
    if len(rows) != 40:
        raise ValueError("Unexpected schedule")
    freeze = HERE/"freeze.json"
    data = dict(commit=REV, plans=plans,
                ollama_digest="365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1")
    if freeze.exists() and json.loads(freeze.read_bytes()) != data:
        raise ValueError("Frozen schedule changed")
    if not freeze.exists():
        freeze.write_text(json.dumps(data, indent=2)+"\n", encoding="utf8")
    paired = []
    for left, right in zip(rows[:20], rows[20:], strict=True):
        if left["case"] != right["case"]:
            raise ValueError("Unpaired IDs")
        paired.append(dict(case=left["case"], split=left["split"], ollama=left["status"],
                           groq=right["status"], both_traces=left["turns"]==right["turns"]==6,
                           both_decisive=left["status"]==right["status"]=="completed"))
    for filename, records in [("cases.csv", rows), ("summary.csv", summary), ("pairs.csv", paired)]:
        with (HERE/filename).open("w", encoding="utf8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
    if sum(map(len, blind.values())) != sum(r["packets"] for r in summary):
        raise ValueError("Packet collision")
    # Keep merits references away from the answer reviewers until answers are locked.
    if guide:
        for kind, tasks in blind.items():
            with zipfile.ZipFile(HERE/f"{kind}-review.zip", "w", zipfile.ZIP_DEFLATED) as out:
                out.writestr("packets.json", json.dumps(tasks, sort_keys=True, indent=2))
                out.writestr("guide.json", json.dumps(guide[kind], indent=2))


if __name__ == "__main__":
    snapshot()
