"""Phase 18.7 CLI. No provider calls until explicitly invoked with the run action."""
import argparse
import json
from pathlib import Path
import re

from app.config import settings
from calibrate_reviewer import approved
from evaluate import RUNS, run, save, schedule, sha
from score_evaluation import publish

PROVIDERS = ("ollama", "groq")
SPLITS = ("development", "holdout")


def schedules(args):
    for split in SPLITS:
        for provider in PROVIDERS:
            name = f"{args.name}-{provider}-{split}"
            folder = RUNS / name
            if folder.is_symlink():
                raise ValueError("Invalid run directory")
            plan, jobs = schedule(argparse.Namespace(
                split=split, provider=provider, model=getattr(args, provider + "_model"),
                repeats=3, swap=True, timeout=args.timeout, case=None))
            yield folder, plan, jobs


def grade(folder, args):
    sources = []
    resolution = None
    if args.reviews:
        root = args.reviews / folder.name
        sources = [json.loads(p.read_bytes()) for p in sorted(root.glob("review-*.json"))]
        if (root / "adjudication.json").exists():
            resolution = json.loads((root / "adjudication.json").read_bytes())
    previous = folder / "metrics.json"
    if previous.exists() and not sources and not args.reviewer:
        old = json.loads(previous.read_bytes())
        if old.get("review_hashes"):
            if old["plan_hash"] != sha(folder / "plan.json") or any(
                sha(folder / (job + ".json")) != digest for job, digest in old["checkpoints"].items()
            ) or set(old["checkpoints"]) != set(json.loads((folder / "plan.json").read_bytes())["jobs"]):
                raise ValueError("Reviewed run changed. Supply the review files again.")
            return old
    report = publish(folder, sources, args.reviewer, resolution)
    if args.reviewer:
        from calibrate_reviewer import identity
        report["calibration_revision"] = identity(args.reviewer)
        save(previous, report)
    return report


def compare(left, right):
    if left["split"] != right["split"] or left["provider"] == right["provider"]:
        raise ValueError("Incompatible providers or splits")
    other = {r["case_id"]: r for r in right["cases"]}
    if set(other) != {r["case_id"] for r in left["cases"]}:
        raise ValueError("Unpaired case schedules")
    paired = []
    for row in left["cases"]:
        peer = other[row["case_id"]]
        delta = {}
        for field in ("correct", "agreement", "quality", "precision_at_5", "recall_at_5",
                      "consistent", "flip"):
            a, b = row[field], peer[field]
            delta[field] = b - a if a is not None and b is not None else None
        a, b = row["citations"]["correctness"], peer["citations"]["correctness"]
        delta["citation_correctness"] = b - a if a is not None and b is not None else None
        paired.append(dict(case_id=row["case_id"], delta=delta))
    comparable = all(left.get(field) == right.get(field) for field in
                     ("scorer_sha256", "review_mode", "local_reviewer", "calibration_revision"))
    return dict(split=left["split"], direction="groq minus ollama",
                comparable_review=comparable, paired=paired if comparable else [],
                providers={r["provider"]: dict(model=r["model"], metrics=r["metrics"],
                           review_mode=r["review_mode"], disputes=len(r["disagreements"]))
                           for r in (left, right)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run", "score"])
    parser.add_argument("--name", required=True)
    parser.add_argument("--ollama-model")
    parser.add_argument("--groq-model")
    parser.add_argument("--timeout", type=int, default=1800)
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--reviews", type=Path)
    parser.add_argument("--reviewer", help="Calibrated local Ollama model")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}", args.name) or args.timeout < 1:
        parser.error("Use a simple campaign name and positive timeout")
    if args.reviewer and not approved(args.reviewer):
        parser.error("Local reviewer requires a passing calibration for this revision")
    campaign = RUNS / "_campaigns" / args.name
    manifest = campaign / "plans.json"
    work = list(schedules(args))
    plans = {folder.name: plan for folder, plan, _ in work}
    if args.action == "run" and not (settings.GROQ_API_KEY or
                                      (settings.OPENAI_API_KEY or "").startswith("gsk_")):
        parser.error("Set GROQ_API_KEY before starting both providers")
    if args.resume or args.action == "score":
        if not manifest.exists():
            parser.error("Campaign not found")
        frozen = json.loads(manifest.read_bytes())
        if args.action == "run" and frozen != plans:
            parser.error("Campaign settings or code changed. Use the original configuration.")
        if set(frozen) != set(plans):
            parser.error("Unexpected campaign schedule")
        plans = frozen
    else:
        if any(folder.exists() for folder, _, _ in work):
            parser.error("A run directory already exists")
        campaign.mkdir(parents=True, exist_ok=False)
        save(manifest, plans)
    reports = {}
    for folder, _, jobs in work:
        plan = plans[folder.name]
        if args.action == "run":
            print("Campaign run", folder.name, flush=True)
            summary = run(folder, plan, jobs, resume=folder.exists())
            if summary["pending"]:
                print("Queue paused. Resume with --resume after resolving the provider or index issue.")
                return 1
        if not (folder / "plan.json").exists() or json.loads((folder / "plan.json").read_bytes()) != plan:
            parser.error("Run missing or plan changed")
        if any(not (folder / (job + ".json")).exists() for job in plan["jobs"]):
            parser.error("Resume the campaign before comparing incomplete runs")
        reports[plan["split"], plan["provider"]] = grade(folder, args)
        if plan["provider"] == "groq":
            split = plan["split"]
            save(campaign / (split + ".json"), compare(*(reports[split, p] for p in PROVIDERS)))
    print("Comparison reports", campaign)
    return int(any(r["errors"] for r in reports.values()))


if __name__ == "__main__":
    raise SystemExit(main())
