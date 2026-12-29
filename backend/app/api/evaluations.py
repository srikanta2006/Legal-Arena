"""Read-only public statistics. No storage paths, review packets or free-form trial text."""
from hashlib import sha256
import json
import math
from pathlib import Path
import re
from typing import Literal

from fastapi import APIRouter, Response
from pydantic import BaseModel, Field

router = APIRouter(prefix="/api/evaluations", tags=["Evaluation"])
ROOT = Path(__file__).resolve().parents[2] / "data/evaluations"
METRICS = {
    "accuracy": ("verdict_accuracy", "rate"),
    "substance": ("substantive_agreement", "rate"),
    "quality": ("argument_quality", "mean_out_of_10"),
    "precision": ("retrieval_relevance", "precision_at_5"),
    "recall": ("retrieval_relevance", "recall_at_5"),
    "citations": ("citation_correctness", "correctness"),
    "consistency": ("judge_consistency", "rate"),
    "fairness": ("adversarial_fairness", "agreement"),
}
STATUS = Literal["completed", "abstained", "timeout", "failed", "missing"]


class CaseStats(BaseModel):
    case_id: str = Field(pattern=r"^LA-[0-9]{3}$")
    status: STATUS
    correct: bool | None = None
    agreement: bool | None = None
    quality: float | None = None
    precision_at_5: float | None = None
    recall_at_5: float | None = None
    citation_rate: float | None = None
    consistent: bool | None = None
    flip: bool | None = None
    target_exposed: bool = False
    target_quote_exposed: bool = False


class RunStats(BaseModel):
    name: str = Field(pattern=r"^[a-zA-Z0-9_-]+$")
    provider: Literal["groq", "ollama"]
    model: str = Field(pattern=r"^[a-zA-Z0-9._:/-]+$")
    split: Literal["development", "holdout"]
    cohort: str
    assigned: int
    recorded: int
    failed: int
    abstained: int
    seconds: float
    review: Literal["unscored", "stale", "mechanical_only", "supplied", "provisional_local"]
    reviewed: int = 0
    packets: int = 0
    disputes: int = 0
    resolved: int = 0
    calibration_recorded: bool = False
    pairs: int = 0
    triples: int = 0
    values: dict[str, float | None]
    cases: list[CaseStats]


def read(folder, name):
    path = folder / name
    if path.is_symlink():
        raise ValueError("Invalid report")
    return path.read_bytes()


def summary(folder):
    raw = read(folder, "plan.json")
    plan = json.loads(raw)
    log = json.loads(read(folder, "summary.json"))
    scheduled = plan["jobs"]
    if not scheduled or any(not re.fullmatch(r"LA-\d{3}-(r[123]|swap)", j) for j in scheduled):
        raise ValueError("Invalid schedule")
    jobs = {row["job"]: row for row in log["trials"]}
    if not jobs.keys() <= set(scheduled):
        raise ValueError("Unexpected trial")
    identifiers = [j[:-3] for j in scheduled if j.endswith("-r1")]
    result = None
    mode = "unscored"
    if (folder / "metrics.json").is_file():
        metrics = json.loads(read(folder, "metrics.json"))
        mode = "stale"
        if (metrics["plan_hash"] == sha256(raw).hexdigest()
                and metrics["checkpoints"].keys() == jobs.keys()
                and all(sha256(read(folder, job + ".json")).hexdigest() == digest
                        for job, digest in metrics["checkpoints"].items())):
            result = metrics
            mode = result["review_mode"]
    result = result or {}
    scores = result.get("metrics", {})
    by_id = {r["case_id"]: r for r in result.get("cases", [])}
    cases = []
    for key in identifiers:
        row = by_id.get(key, {})
        cases.append(CaseStats(**(row | dict(case_id=key,
            status=jobs.get(key + "-r1", {}).get("status", "missing"),
            citation_rate=row.get("citations", {}).get("correctness")))))
    values = {}
    for key, (section, field) in METRICS.items():
        value = scores.get(section, {}).get(field)
        if value is not None and (not math.isfinite(value) or not 0 <= value <= (10 if key == "quality" else 1)):
            raise ValueError("Invalid metric")
        values[key] = value
    comparable = {k: v for k, v in plan.items() if k not in ("provider", "model")}
    comparable.update(review=mode, reviewer=result.get("local_reviewer"),
                      calibration=result.get("calibration_revision"),
                      scoring=result.get("scorer_sha256"))
    return RunStats(
        name=folder.name, provider=plan["provider"], model=plan["model"], split=plan["split"],
        cohort=sha256(json.dumps(comparable, sort_keys=True).encode()).hexdigest(),
        assigned=len(scheduled), recorded=len(jobs), review=mode,
        failed=sum(r["status"] in {"failed", "timeout"} for r in jobs.values()),
        abstained=sum(r["status"] == "abstained" for r in jobs.values()),
        seconds=sum(float(r["seconds"]) for r in jobs.values()),
        reviewed=result.get("reviewed", 0), packets=result.get("review_packets", 0),
        disputes=len(result.get("disagreements", [])), resolved=len(result.get("adjudicated", [])),
        calibration_recorded=bool(result.get("calibration_revision")),
        pairs=scores.get("adversarial_fairness", {}).get("decisive_pairs", 0),
        triples=scores.get("judge_consistency", {}).get("decisive_triples", 0),
        values=values, cases=cases)


@router.get("", response_model=list[RunStats])
def evaluations(response: Response):
    response.headers["Cache-Control"] = "no-store"
    items = []
    if ROOT.is_dir():
        for folder in ROOT.iterdir():
            if folder.name.startswith("_") or folder.is_symlink() or not folder.is_dir():
                continue
            try:
                items.append((folder.stat().st_mtime_ns, summary(folder)))
            except (OSError, ValueError, TypeError, KeyError, AttributeError):
                continue
    return [row for _, row in sorted(items, key=lambda pair: pair[0], reverse=True)]
