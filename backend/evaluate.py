"""Run from backend. See docs/evaluation-runner.md for the resumable CLI."""
import argparse
from app import observability as obs
from app.observability.storage import writer
from uuid import uuid4
from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import time

from pydantic import BaseModel, ConfigDict, Field

from app.config import settings
from app.services.evaluation_trial import TrialRequest, TrialResult
from audit_benchmark import DATA, REPORT, validate

HERE = Path(__file__).resolve().parent
RUNS = HERE / "data/evaluations"


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def fingerprint():
    files = [Path(__file__), HERE / "audit_benchmark.py", *sorted((HERE / "app").rglob("*.py"))]
    return hashlib.sha256("".join(sha(p) for p in files).encode()).hexdigest()


def execute(request, timeout):
    try:
        process = subprocess.run(
            [sys.executable, "-m", "app.services.evaluation_trial"],
            input=request.model_dump_json().encode(), stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL, cwd=HERE, timeout=timeout, check=True,
            env={**os.environ, "PYTHONUTF8": "1",
                 "OBSERVABILITY_DB": str(Path(settings.OBSERVABILITY_DB).resolve()),
                 "OBSERVABILITY_ENABLED": str(settings.OBSERVABILITY_ENABLED),
                 "COURT_TRACE": json.dumps({k:v for k,v in obs.current.get().items()
                                             if k in {"mode","campaign_id","debate_id","case_id","provider"}}), "LANGCHAIN_TRACING_V2": "false",
                 "LANGSMITH_TRACING": "false", "ANONYMIZED_TELEMETRY": "False"},
        )
        return TrialResult.model_validate_json(process.stdout)
    except subprocess.TimeoutExpired:
        return TrialResult(status="timeout", error="deadline")
    except (ValueError, OSError, subprocess.CalledProcessError):
        return TrialResult(status="failed", error="worker_error")


class Checkpoint(BaseModel):
    model_config = ConfigDict(extra="forbid")
    job: str
    plan_hash: str
    elapsed_seconds: float = Field(ge=0)
    finished_at: datetime
    result: TrialResult


def save(path, obj):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf8") as f:
        json.dump(obj, f, indent=2)
        f.flush()
        os.fsync(f.fileno())
    os.replace(tmp, path)


def schedule(args):
    records = validate()
    audit = json.loads(REPORT.read_bytes())
    if sha(DATA / "manifest.json") != audit["manifest_sha256"]:
        raise ValueError("Audit and dataset disagree")
    selected = [(case, src) for case, ref, src in records if ref.split == args.split
                and (not args.case or case.case_id in args.case)]
    if not selected or args.case and {c.case_id for c, _ in selected} != set(args.case):
        raise ValueError("Case selection does not match split")
    model = args.model or (settings.OLLAMA_MODEL or "llama3:latest" if args.provider == "ollama"
                           else settings.GROQ_MODEL or "openai/gpt-oss-120b")
    jobs = {}
    for case, src in selected:
        for n in range(1, args.repeats + 1 + int(args.swap)):
            swap = n > args.repeats
            tag = "swap" if swap else f"r{n}"
            jobs[f"{case.case_id}-{tag}"] = TrialRequest(
                case=case.to_case(), as_of=src.decision_date, model=model, provider=args.provider,
                affirmative="defence" if swap else "prosecution", index_sha256=audit["index_sha256"])
    plan = dict(provider=args.provider, model=model, split=args.split, rounds=3, repeats=args.repeats,
                swap=args.swap, temperature=0, timeout_seconds=args.timeout, jobs=list(jobs),
                manifest_sha256=audit["manifest_sha256"], index_sha256=audit["index_sha256"],
                audit_sha256=sha(REPORT), code_sha256=fingerprint(), embeddings=audit["embeddings"],
                primary="r1", affirmative="prosecution except swap", trial_retries=0)
    return plan, jobs


def report(folder, plan, completed):
    totals = Counter(c.result.status for c in completed)
    failures = Counter(c.result.error for c in completed if c.result.error)
    summary = dict(provider=plan["provider"], model=plan["model"], split=plan["split"],
                   assigned=len(plan["jobs"]), recorded=len(completed),
                   pending=len(plan["jobs"]) - len(completed), statuses=dict(totals),
                   errors=dict(failures), trials=[
                       dict(job=c.job, status=c.result.status, error=c.result.error,
                            seconds=c.elapsed_seconds, rounds=len(c.result.rounds))
                       for c in completed])
    save(folder / "summary.json", summary)
    return summary


def run(folder, plan, jobs, resume=False):
    with writer(), obs.span("benchmark_finished", mode="evaluation"):
        obs.emit("benchmark_started", status="started")
        return _run(folder, plan, jobs, resume)


def _run(folder, plan, jobs, resume):
    path = folder / "plan.json"
    if resume:
        if not path.exists() or json.loads(path.read_bytes()) != plan:
            raise ValueError("Run plan changed or missing. Choose a new run name.")
    else:
        folder.mkdir(parents=True, exist_ok=False)
        save(path, plan)
    key = sha(path)
    done = []
    pending = []
    for job in jobs:
        checkpoint = folder / (job + ".json")
        if checkpoint.exists():
            entry = Checkpoint.model_validate_json(checkpoint.read_bytes())
            if entry.job != job or entry.plan_hash != key:
                raise ValueError("Checkpoint belongs to a different trial")
            done.append(entry)
        else:
            pending.append(job)
    summary = report(folder, plan, done)
    for job in pending:
        print(f"Running {job} ({len(done)+1}/{len(jobs)})", flush=True)
        start = time.monotonic()
        request = jobs[job]
        with obs.scope(mode="evaluation", campaign_id=key[:32], debate_id=uuid4().hex,
                                 case_id=obs.identity(key + job), provider=request.provider):
            measured = obs.perf_counter()
            obs.emit("trial_started", status="started")
            result = execute(request, plan["timeout_seconds"])
            status = "timed_out" if result.status == "timeout" else result.status
            reason = {"deadline":"timeout", "quota":"quota", "provider":"provider",
                      "index_mismatch":"index", "verification":"verification"}.get(result.error)
            obs.emit("trial_finished", status=status, latency_ms=obs.elapsed(measured),
                     error_code=(reason or "internal") if result.error else None)
        entry = Checkpoint(job=job, plan_hash=key, elapsed_seconds=round(time.monotonic()-start, 2),
                           finished_at=datetime.now(timezone.utc), result=result)
        save(folder / (job + ".json"), entry.model_dump(mode="json"))
        done.append(entry)
        summary = report(folder, plan, done)
        print(job, result.status, result.error or "", entry.elapsed_seconds, flush=True)
        if result.error in {"quota", "index_mismatch"}:
            break
    return summary


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", default="development")
    parser.add_argument("--provider", choices=["ollama", "groq"], default="ollama")
    parser.add_argument("--model")
    parser.add_argument("--split", choices=["development", "holdout"], default="development")
    parser.add_argument("--case", action="append", help="Select one or more IDs within the split")
    parser.add_argument("--repeats", type=int, choices=[1, 2, 3], default=3)
    parser.add_argument("--swap", action="store_true", help="Add one separate role reversal per case")
    parser.add_argument("--timeout", type=int, default=1800, help="Seconds per worker including startup")
    parser.add_argument("--resume", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    if args.timeout < 1 or not args.run or not args.run.replace("-", "").replace("_", "").isalnum():
        parser.error("Provide a positive timeout and a simple run name")
    plan, jobs = schedule(args)
    if args.dry_run:
        print(json.dumps(plan, indent=2))
        return 0
    if args.provider == "groq" and not (settings.GROQ_API_KEY or
                                        (settings.OPENAI_API_KEY or "").startswith("gsk_")):
        parser.error("Set GROQ_API_KEY in the environment")
    folder = RUNS / args.run
    if folder.is_symlink():
        parser.error("Run directory must not be a symbolic link")
    summary = run(folder, plan, jobs, args.resume)
    print(folder / "summary.json", summary["statuses"])
    return int(bool(summary["errors"] or summary["pending"]))


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit("Interrupted. Resume with the same options and --resume.")
    except FileExistsError:
        sys.exit("Run exists. Use --resume or choose another run name.")
    except (ValueError, OSError) as error:
        sys.exit(f"Unable to validate run ({type(error).__name__}). Check the plan, files and split.")
