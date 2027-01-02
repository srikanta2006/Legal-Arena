# Research batch 2.1

The original [research results](../RESEARCH_BATCHES.md) are frozen at commit 0bafb91. This is a paired engineering regression study. Reusing these examples to diagnose and revise the implementation makes the results exploratory, including the split originally labelled holdout. No court outcome, user study or hosted model was evaluated.

## Retrieval

The original 60 queries use 20 cases, each with a dense control, partial hints and a distractor. We added four paired questions with correct and incorrect hints, then checked complete hints on 20 cases against the archived [comparison](../retrieval-comparison.csv). All rankings use up to five distinct document IDs. Recall averages matched/expected per case. Precision divides matches by five even when fewer than five documents qualify.

The initial broad search relaxed the statute filter. It reduced partial-hint holdout recall from 71.67% to 64.44%. Its [ledger](broad-search.jsonl) and [summary](broad-summary.csv) are preserved. The final implementation keeps the statute filter and protects the top result of the section-independent ranking. A section hint can promote a candidate returned by dense or lexical ranking. Explicit query references and requested clause lookups retain exact lookup behavior. A wrong statute can still restrict the candidate pool. Matching a candidate does not establish that a hint is legally applicable.

| Original holdout, 15 cases | Recall before | Recall after | Expected IDs before and after | Complete cases before and after |
|---|---:|---:|---:|---:|
| Dense, laws in text | 64.44% | 64.44% | 24 → 24 | 5 → 5 |
| Partial hints | 71.67% | 67.78% | 27 → 25 | 5 → 4 |
| Misleading hints | 61.11% | 61.11% | 22 → 22 | 3 → 3 |
| Complete correct hints, separate control | 100% | 86.67% | 38 → 32 | 15 → 9 |

The complete-hint regression affects LA-006, LA-007, LA-008, LA-009, LA-010 and LA-020. Keeping the top result independent cannot recover a hinted authority outside the candidate pool. Do not replace the baseline retrieval numbers with a claim of overall improvement. Keep the new ranking experimental until tested on a fresh benchmark with a predeclared tradeoff between incorrect promotion and lost coverage.

Across the original 20 distractors, first place fell from 20 to 2. All 20 still appeared in the top five. On the four extra questions, all expected IDs stayed in the top five under either hint. Correct-hint first place fell from four to three. Wrong-hint first place fell from four to zero. The additional questions are related examples with constructed labels, not independent expert annotations.

See [paired rankings](paired-search.csv) and [split results](search-summary.csv). The exact clause lookup in the coverage audit is a separate capability and cannot demonstrate ordinary retrieval accuracy.

## Citation protocol

The baseline and rerun use the same local Ollama Llama 3 model digest and supplied evidence. The original 100 include 20 valid claims and 80 invalid probes. Four additional propositions each have five variants. The additional historical date is a deliberately extreme negative control. Source metadata is in the [input manifest](inputs.json) and [original plan](../citation-plan.json).

An explicit as_of now gates eligibility before model review. This rejects sources outside known bounds. Some dates are proxies based on the enactment year. An absent date does not trigger a check. The experiment cannot establish which statute applies to an event, resolve transitional rules, or certify a particular edition.

The local reviewer checks supported single passages again for entailment, changed conditions and reversed effects. A single potentially legal claim classified as nonlegal may be recovered only with affirmative passage support. These additional calls have a runtime cost. Narrow text checks cover certain changes in alternatives and conditional outcomes. The first pass scored 98/100 but accepted a reversed burden. The [initial ledger](initial-claims.jsonl) and [metrics](initial-summary.csv) retain that run. The last pass adds a check on the whole single source before relying on selected excerpts. The courtroom application audit also uses the text checks, but the citation experiment exercises verify_argument and verify_claims only.

### Results on the original 100

| Measure | Baseline | Final |
|---|---:|---:|
| Correct decisions | 78 | 99 |
| True accepts / false accepts | 19 / 21 | 19 / 0 |
| True rejects / false rejects | 59 / 1 | 80 / 1 |
| Precision | 47.50% | 100% |
| Recall | 95% | 95% |
| F1 | 63.33% | 97.44% |

Nineteen of the 21 net gains came from blocking future sources. All 10 contradictions were rejected, including the two earlier errors. The previously rejected witness-competence paraphrase passed. The stricter second check rejected the valid advocate-access paraphrase in 10-supported. On the 50 cited semantic examples alone, correct decisions rose from 47 to 49. Zero observed false accepts on these constructed probes is not a guarantee of safety.

See [citation results](claims-summary.csv) and [individual decisions](paired-claims.csv). Retain the failed example for review. Freeze this evaluation before testing fresh material or another provider.

The separate 20 extra probes improved from 16/20 to 20/20. All four gains were wrong-date rejections. The other 16 decisions were already correct. These four proposition families offer little evidence about broader semantic generalisation.

The backend suite passed all 311 tests with the live-index probes enabled.

## Reproduction

From backend with the [original environment](../RESEARCH_BATCHES.md), the same audited index and model installed, run the following in a separate copy with no after-*.jsonl files. Completed ledgers resume without new inference. Preserve all original input files. Use the baseline code and the same runner with before search and before claims to regenerate the extra baseline probes in a separate empty ledger directory.

```powershell
python ../submission/batch21/run.py after search
python ../submission/batch21/run.py after controls
python ../submission/batch21/run.py after claims
python ../submission/batch21/analyze.py
```

The last command recomputes both summaries and paired files offline. The earlier exploratory iterations are archived observations. Running final code reproduces the final protocol only. No benchmark labels, production deployment or provider configuration were changed.
