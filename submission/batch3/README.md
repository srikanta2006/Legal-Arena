# Research Batch 3 — First-run courtroom evaluation

## Snapshot

26 of 40 assignments attempted. Of those, 10 returned decisive rulings, 13 abstained and three failed. Fourteen Groq holdout cases remain unattempted. Legal accuracy and quality await independent review.

| Provider and split | Assigned | Decisive | Abstained | Failed | Missing | Traces | Recall@5 | Precision@5 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Ollama development | 5 | 2 | 3 | 0 | 0 | 5 | 98% | 54% |
| Ollama holdout | 15 | 7 | 7 | 1 | 0 | 14 | 98.21% | 50% |
| Groq development | 5 | 1 | 3 | 1 | 0 | 4 | 97.5% | 62.5% |
| Groq holdout | 15 | 0 | 0 | 1 | 14 | 0 | — | — |

Both providers returned full records for LA-002 through LA-005 only. Both gave a decisive ruling on LA-002 and abstained on the other three. No holdout comparison is possible. Groq failed on LA-001 and LA-006 due to quota. Ollama failed verification on LA-014. The saved error combines privacy and citation checks and does not identify a specific cause.

**Primary diagnostic finding.** All seven Ollama holdout abstentions had full labelled recall and zero citation slots. [Offline replay](rule-counts.csv) of the unchanged candidate_rules function on the saved chunk IDs produced zero rule candidates on all 42 advocacy turns in these cases. All seven decisive holdout trials had candidates on all 42 turns. This identifies a gap between finding an authority and selecting a usable proposition. It does not imply that every abstention was legally wrong. LA-003 and LA-005 had candidates and still ended in abstention for both providers.

The 23 traces contained 121 citation slots, with no unknown retrieved IDs or flagged date-bound violations. Four Ollama and three Groq development traces included target judgments. No scored holdout trace contained a target judgment, but LA-018 retrieved a statutory quotation from the target PDF. The 171 review packets cover 10 verdict classifications, 138 submissions and 23 merits reviews. No reviewer grades have been supplied.

## Protocol

The retrieval and citation engines are frozen at [082c3f5](https://github.com/srikanta2006/Legal-Arena/commit/082c3f51f49e31d8f137a7fe7d2fec668bf84e41). The [manifest](freeze.json) records the application fingerprint, dataset manifest, audit, Chroma index, local model digest and four schedules. The hosted model is identified by API model name only. The report checks the working code fingerprint on this Windows checkout. Do not edit application code or change weights, inputs or the local index while continuing a run.

Each provider was assigned five development and fifteen holdout cases, with one fresh three-round trial per case. No case retries, repeats or role swaps. Prosecution argues yes. Each worker uses the recorded decision date, temperature zero and an 1,800-second deadline. These cases were previously used for retrieval tuning. The original holdout designation describes the dataset split and does not imply unseen validation.

The first Groq trial stopped on a quota error. The provider error saved by the worker did not identify the type. LA-002 onward used the deployment's 18-second request spacing. After LA-006 also failed, a separate one-token diagnostic returned HTTP 429 for the daily request limit with zero of 100 remaining. It used no trial text. Timing results across providers are not comparable. Both failures stay in the denominator.

## Interpretation

The [assignment ledger](cases.csv) distinguishes completed rulings, abstentions after all three rounds, failed attempts and missing assignments. Missing means no checkpoint. A failed worker supplies no transcript. The [summary](summary.csv) reports retrieval only for six-turn records, including abstentions. Each turn uses the first five distinct authorities. Precision divides by five. Recall divides by the number of labelled authorities. Turn averages are averaged across cases. These results use live advocate queries and the courtroom's law expansion, so they are separate from Batch 2.1.1's single-query controls.

The [paired table](pairs.csv) compares trial status only. A shared completed status cannot establish agreement on the proposition. Zero unknown chunks or date-bound violations cannot establish semantic support or the correct historical edition. The target exposure field covers the full returned context. Target-derived statutory quotations have a separate flag.

## Reviewer handoff

The local reviewer passed only 9/12 [calibration tasks](../reviewer-calibration.json). Automated substantive grades are withheld. Recruit two qualified independent reviewers and use the [calibration exercises](../reviewer-pack/packets.json), [schemas](../reviewer-pack/schemas.json) and [rubric](../../docs/evaluation-metrics.md). Preserve each original response. Do not share the assignment ledger, answer keys or provider metadata with reviewers.

1. Give each reviewer the [answer pack](answer-review.zip). Lock their independent classifications before sharing reference outcomes.
2. Use the [argument pack](argument-review.zip) for the public submissions and the [merits pack](merits-review.zip) for rulings and reference material. Each archive contains a JSON guide and packets keyed by opaque IDs. Outputs are shuffled by sorting these hashes. Textual clues may still reveal roles or providers.
3. Return a JSON object keyed by packet ID for each task. Combine the three objects separately for each reviewer. Use the [offline scoring workflow](../../docs/evaluation-campaign.md) to preserve disagreements, resolve disputes independently and record missing reviews. Only distribute packs from the same snapshot. Stability and role fairness require separate runs.

## Reproduction and recovery

Use the original backend virtual environment, audited Chroma collection and Ollama digest. Keep tracing disabled. Run the following from backend. Use the existing local run folders under data/evaluations. The generated report includes checkpoint digests. Private queries and strategy memory are excluded. Keep API credentials in the environment.

```powershell
# After sufficient Groq capacity is available, continue only unattempted cases
$env:MODEL_INTERVAL_SECONDS = '18'
python evaluate.py --run research3-groq-holdout --provider groq --model openai/gpt-oss-120b --split holdout --repeats 1 --resume
# Recompute mechanical results and review packets without inference
python ../submission/batch3/report.py
python ../submission/batch3/diagnose.py
```

The resume command requires the existing checkpoints. Keep each quota-limited first attempt sealed. Never substitute a successful later run for a failed primary observation. The offline script rewrites mechanical reports and review packs, so preserve any subsequent human annotations separately.
