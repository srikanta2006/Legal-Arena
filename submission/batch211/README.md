# Research 2.1.1 — Retrieval coverage

**Decision** — Freeze after one iteration. The comparison uses the same cases, dates, labels, index and five-authority cutoff as [Batch 2.1](../batch21/README.md) at f8484b9. The labels were already visible during development. Treat these as paired regression checks, not independent validation.

## Change

Long documents can occupy many of the first 20 chunk slots. For an explicit section hint missing from that pool, ordinary hybrid search now makes at most one extra filtered dense search and uses a deeper slice of the existing lexical ranking. With five requested results, the reserve examines up to 100 chunks per ranking. Only missing hinted sections can enter from this pool. The independent lead, direct lookups, date and statute filters, metadata and output limit are retained. A deeper match does not prove legal relevance. The extra read can increase latency, which was not benchmarked.

## Results

The 88 queries comprise 60 original robustness probes, eight extra probes and 20 complete-hint controls. The table shows mean recall at five across the original 15 holdout cases. Each case contributes equally.

| Query type | Original | Batch 2.1 | Single iteration | Matched IDs after | Complete cases after |
|---|---:|---:|---:|---:|---:|
| Full correct hints | 100% | 86.67% | 100% | 38/38 | 15/15 |
| Partial hints | 71.67% | 67.78% | 71.67% | 27/38 | 5/15 |
| Misleading hints | 61.11% | 61.11% | 61.11% | 22/38 | 3/15 |
| Dense control | 64.44% | 64.44% | 64.44% | 24/38 | 5/15 |

Full-hint coverage also recovered from 12/14 to 14/14 on development cases. All eight extra probes retained the expected authority. Ten of 88 rankings changed, none at first place. The original 20 distractors ranked first 20 times before Batch 2.1, twice in Batch 2.1 and twice now. All 20 still appeared in the first five. Do not describe this as rejecting misleading suggestions.

With partial hints, LA-007 and LA-009 each gained one expected ID. LA-008 gained in-ipc-s24 but lost in-ipc-s378. The aggregate recovery does not mean every case improved. The full-hint figure measures retrieval given correct identifiers, not discovery without help.

See [per-query changes](paired-search.csv) and [split metrics](search-summary.csv). Before refers to f8484b9 and after to this iteration.

## Regression checks

All 312 backend tests passed with the live index enabled. All 120 local Ollama citation outcomes and reason codes matched Batch 2.1. The original probes scored 99/100 with one false rejection (10-supported), no false accepts and 97.44% F1. The additional probes scored 20/20. These probes supply passages directly and do not measure end-to-end retrieval or courtroom quality. See [metrics](claims-summary.csv) and [paired decisions](paired-claims.csv).

## Reproduction

Use the [original local environment](../RESEARCH_BATCHES.md) from backend. The runner verifies the archived inputs and model and resumes existing ledgers. For a fresh run use a copy without the three after-*.jsonl files. The final command only needs Python and the archived results.

```powershell
python ../submission/batch211/run.py after search
python ../submission/batch211/run.py after controls
python ../submission/batch211/run.py after claims
python ../submission/batch21/analyze.py --batch211
```
