"""Aggregate only validated events. Child durations overlap their parents."""
from collections import Counter, defaultdict
from math import ceil
from statistics import mean, median


def timings(rows):
    values = sorted(r.latency_ms for r in rows if r.latency_ms is not None)
    n = len(values)
    return dict(samples=n, mean=round(mean(values), 2) if n else None,
                p50=median(values) if n else None, p95=values[ceil(.95*n)-1] if n else None)


def metrics(rows):
    models = [e for e in rows if e.event == "model"]
    reported = [e.total_tokens for e in models if e.total_tokens is not None]
    retrievals = [e for e in rows if e.event == "retrieval" and e.status == "completed"]
    counts = Counter(r.event for r in rows)
    def total(key):
        values = [getattr(e, key) for e in models if getattr(e, key) is not None]
        return sum(values) if values else None

    return dict(inputs=total("input_tokens"), outputs=total("output_tokens"), calls=len(models), reported=len(reported), tokens=sum(reported) if reported else None,
                model_latency=timings(models), retries=counts["retry"], corrections=counts["correction"],
                failed_calls=sum(e.status == "failed" for e in models),
                failed_checks=Counter(e.check for e in rows if e.event=="verification" and e.status=="failed" and e.check),
                rejections=counts["rejection"], verifications=counts["verification"],
                retrievals=len(retrievals), empty=sum(r.retrieval_count == 0 for r in retrievals),
                authorities=sum(r.retrieval_count or 0 for r in retrievals),
                chunks=sum(r.chunks or 0 for r in retrievals), retrieval_latency=timings(retrievals),
                retrieval_failures=counts["retrieval"]-len(retrievals),
                errors=Counter(e.error_code for e in rows if e.error_code))


def summaries(rows):
    groups = defaultdict(list)
    for row in rows:
        if row.debate_id:
            groups[row.debate_id].append(row)
    for key, items in groups.items():
        start = next((e for e in items if e.event=="trial_started"), None)
        if not start:
            continue
        end = next((e for e in items if e.event=="trial_finished"), None)
        status = end.status if end else "unfinished"
        if status == "completed" and any(e.event=="abstention" for e in items):
            status = "abstained"
        yield dict(id=key, started=start.timestamp, mode=start.mode, provider=start.provider,
                   level=start.level, campaign=start.campaign_id, status=status,
                   models=sorted({e.model for e in items if e.model}),
                   rounds=sum(e.event=="round_completed" for e in items),
                   latency_ms=end.latency_ms if end else None), items


def aggregate(trials):
    rows = [e for _, events in trials for e in events]
    agents = {}
    for name in ("prosecution", "defence", "judge", "coach"):
        subset = [e for e in rows if e.agent == name]
        if subset:
            turns = [e for e in subset if e.event in ("agent","verdict","assistance")]
            agents[name] = dict(**metrics(subset), latency=timings(turns),
                                failures=sum(e.status=="failed" for e in turns))
    providers = {p:metrics([e for e in rows if e.provider == p])
                 for p in sorted({e.provider for e in rows if e.provider})}
    return dict(**metrics(rows), agents=agents, providers=providers,
                outcomes=Counter(t["status"] for t,_ in trials),
                activity=Counter(t["started"].date().isoformat() for t,_ in trials),
                latency=timings([e for e in rows if e.event=="trial_finished"
                                 and e.status in ("completed","abstained")]))
