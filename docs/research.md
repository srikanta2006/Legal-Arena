# Research record and interpretation

[Documentation](README.md) / Research · [Frozen evaluation protocol](evaluation.md) · [Limits](limitations.md)

**Research question.** Can an adversarial simulation make the connection between a disputed fact, a legal authority, an opposing inference and a judicial finding inspectable? A useful examination separates execution, traceability, legal support and consistency. One measure cannot answer all four questions.

## What changed and what was observed

| Investigation | Intervention | Evidence and limits |
| --- | --- | --- |
| Can both parties finish a trial? | Bring provider transports under common courtroom checks and constrain rule selection. | In the [original eight scenarios](OLLAMA_EIGHT_CASES.md) and the [shared-engine comparison](SHARED_COURTROOM_BENCHMARK.md), final records rose from 3/8 to 8/8 and scored rounds from 12/24 to 24/24. Both used local Llama 3. Code and corpus changed together. This measures completion. |
| Do speakers move the dispute forward? | Introduce issue progression, response targets and similarity checks. | [Two-case exploration](OLLAMA_ISSUE_BENCHMARK.md) and [four held-out fictional records](BLIND_OLLAMA.md). A low text similarity can conceal the same inference. A different opening alone is weak evidence of progress. |
| Can we locate the premise under attack? | Attach structured IRAC summaries, fact numbers, rules and reply links. | The [IRAC experiment](IRAC_BENCHMARK.md) reports 24/24 linked submissions and 20/20 matching response targets per IRAC run. The same model took several roles. A correct target does not imply a persuasive answer. |
| Does the asserted fact support the condition? | Add separate element and premise checks. | The [single fictional railway record](ELEMENT_BENCHMARK.md) exposes the distinction between a disputed premise and proof. Follow-up reruns used known facts. |
| Can an advocate argue conditionally? | Constrain interpretations and responses to a proposed reading. | [Conditional experiment](CONDITIONAL_BENCHMARK.md) used one known and one new case. On the known railway input, explicit applications moved from zero at baseline to three in the frozen revision and one in the final rerun. Improvement was uneven. |
| Can retrieval supply the required material? | Add authority versions, date filtering and context expansion. | [Original audit](benchmark-audit-v1.md) and [remediation](benchmark-audit-v1-remediated.md). Mapped occurrences went from 35/62 to 62/62. Holdout hits among available pairs went from 19/21 to 38/38. The denominator changed. |
| What resources did execution use? | Collect typed operation events and durations. | [Phase 21](phase21.md) recorded a 198-second local simulation, 25 chat calls and 17,913 reported tokens. The separate 3.37% median overhead comparison used ten scripted pairs. Neither estimates production throughput. |

Use each linked report for the exact prompts policy, cases, version identifiers and associated artifacts. Early replay commands may target an earlier API. Check out the reported revision in isolation for historical reproduction. Do not disable current authentication to run old scripts.

## How to evaluate a new build

![Benchmark flow](assets/diagrams/09-evaluation.svg)

1. Freeze the [manifest](../data/benchmarks/v1/manifest.json), source hashes, code revision, index, model IDs and sampling policy. Keep LA-001 through LA-005 for development. Report LA-006 through LA-020 separately. Exposure to a public decision during model training remains possible.
2. Run `python evaluate.py --dry-run` from `backend`. The default preview has 15 jobs, five development cases repeated three times. A [single smoke trial](evaluation-runner.md) checks the pipeline. Use a new run name and check provider credits before live work.
3. For a [paired campaign](evaluation-campaign.md), schedule three fresh repetitions and a separate role swap for each case and provider. Twenty cases × four assignments × two providers gives 160 jobs. The scripted interruption and resume tests verify accounting. They provide no live model ranking.
4. Use the first run for primary measures. Keep errors, abstentions and missing trials in the assigned totals. Apply reviewer calibration, preserve independent grades and adjudicate disputes. Sealed checkpoints are the evidence of execution. Telemetry is supplementary.
5. Read [the seven definitions](evaluation-metrics.md). Verdict accuracy asks whether the proposition was answered correctly. Substantive agreement also requires the material reasoning. Argument quality uses a five-part rubric. Retrieval relevance reports precision and recall at five. Citation correctness concerns reviewed claim–passage pairs. Judge consistency compares three decisive answers. Fairness compares a role swap under fixed polarity.
6. Publish sample sizes, missingness, provider settings and reviewer provenance with results. With 15 holdouts a single case changes the all-assigned accuracy by roughly 6.67 percentage points. High completion or a well-formed verdict cannot substitute for review.

## Defensible conclusions

The repository demonstrates an inspectable public debate, verification gates, resumable human turns, a versioned evaluation design and execution measurement. The retrieval audit used known questions and law hints. Two holdout probes retrieved statutory fragments from target PDFs even though no holdout target judgment was retrieved as a judgment. Distinguish those exposures in any report.

The local experiments cannot establish provider equivalence. A strong follow-up would use a new independent holdout after exposure, qualified blinded reviewers and paired live runs with explicit model versions. Keep later research separate from frozen v1 results.
