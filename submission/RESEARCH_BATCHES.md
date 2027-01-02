# LegalArena research batches 1 and 2

**Main findings.** All 20 deliberately incorrect law hints ranked first. The standalone citation checks made 78 correct decisions in 100 controlled probes. Of 21 false acceptances, 19 were wrong-era sources. The remaining two were contradictions. Treat supplied laws as suggestions and check source dates independently of textual support.

The application was evaluated at revision 0ed0cb7 using its existing local index and local model. No application code, public deployment or original benchmark labels were changed. These are exploratory engineering tests with constructed inputs. They do not measure court outcome accuracy or student learning.

## 1. Robustness to user-supplied laws

Twenty exercises each received three additional queries. We retained the original case text, question, decision date, MiniLM index, eligibility policy and cutoff of five distinct authorities. A preflight checked the benchmark and index fingerprint. The [new plan](robustness-plan.json) records every hint and expected ID. The original 60 queries remain [separate](retrieval-comparison.csv). The [combined summary](retrieval-summary.csv) contains all six conditions.

| Condition | Dev mean recall | Holdout matches | Holdout precision@5 | Holdout mean recall@5 | Fully covered holdouts |
| --- | ---: | ---: | ---: | ---: | ---: |
| Dense, no hints | 64.0% | 24/38 | 32.0% | 64.4% | 6/15 |
| Dense, full hints in text | 68.0% | 24/38 | 32.0% | 64.4% | 5/15 |
| Hybrid, no hints | 72.0% | 23/38 | 30.7% | 61.1% | 5/15 |
| Hybrid, partial hints | 78.0% | 27/38 | 36.0% | 71.7% | 5/15 |
| Hybrid, incorrect hint | 64.0% | 22/38 | 29.3% | 61.1% | 3/15 |
| Hybrid, full hints | 100% | 38/38 | 50.7% | 100% | 15/15 |

Precision and recall count only the benchmark's listed IDs. Precision divides by five. Recall divides by the number expected for each case, then averages over cases. Matched pairs pool counts, so 22/38 and 23/38 can yield the same mean recall. A returned authority absent from the labels is not necessarily legally irrelevant.

**Dense control.** The dense path ignores the separate law field. We appended the complete semicolon-delimited list to the query instead. This supplies the same law names but does not force exact matches. The holdout mean did not improve. Compare this with hybrid search, which uses the law field to filter and prioritise documents.

**Partial hints.** We kept the first floor(n/2) hints in benchmark order. LA-001, the only singleton, received the statute name alone. Relative to hybrid without hints, the holdout mean rose 10.6 percentage points. A paired case bootstrap (10,000 resamples, seed 2301) gives a descriptive 95% interval of −5.6 to +28.3 points. The data do not establish a reliable gain across new cases.

**Incorrect hints.** We supplied one real, date-eligible, non-target provision per case, usually from the same legal domain. It ranked first in 20/20 queries. The [fusion code](../backend/app/rag/hybrid.py) prepends pinned matches. The [scope logic](../backend/app/rag/legislation.py) can also limit the set of statutes searched. This stress test deliberately exercises that design. It does not estimate how frequently real users enter incorrect laws.

Compared with unhinted hybrid search, LA-015 lost in-telecom-r2, LA-017 lost in-honour-s3 and LA-018 lost in-bihar-r4A. LA-010 gained in-ipc-s420 and LA-016 gained in-coi-a19. The net mean change was zero, with a paired interval of −15.6 to +18.9 points. See [per-case changes](retrieval-changes.csv). The incorrect condition differs in both hint quantity and accuracy from the full condition.

The full-hint improvement over unhinted hybrid was 38.9 points (paired interval +22.2 to +55.6). The small, previously inspected benchmark and known reference hints limit generalisation. The [audit](retrieval-audit.json) also identifies historical and quotation exposure concerns. These results use one five-authority query per condition, unlike a multi-turn trial.

**Next decision.** Test a separate unhinted retrieval path alongside explicit hints and flag disagreements. Preserve the current baseline, then compare on new cases. Avoid treating a pinned citation as independently discovered support.

## 2. Citation verification protocol

The [frozen plan](citation-plan.json) contains synthetic test inputs, expected decisions, source metadata and the model digest. Its negative test statements are deliberately incorrect or unsupported. Do not use them as legal advice or authorities.

The suite uses 20 paraphrases derived from 20 curated BNS, BNSS and BSA chunks. Each family contributes five probes. The reference decisions were constructed for this study and have not been independently adjudicated. They are paired stress tests, not 100 independent legal questions.

1. Supported paraphrase with a genuine chunk.
2. Same statement with a different genuine chunk, rotated by ten positions.
3. Same statement with an invalid test key absent from the catalog. These are sentinel IDs, not invented case citations.
4. Same modern passage supplied for a 2022 as-of question, before the selected modern law existed. This tests an anachronistic source. It does not test every amendment, savings rule or whether an older statute contained similar language.
5. Ten uncited propositions and ten deliberately distorted propositions with the real source.

**Scope.** The test supplies verified chunks directly to the application's [identity checks](../backend/app/rag/citations.py) and [claim checker](../backend/app/rag/claims.py). It runs local Ollama llama3:latest, digest 365c0bd3c000a25d28ddbf732fe1c6add414de7275464c4e4d1c3b5fcb5d8ad1. The model is under test and does not set the reference answers. Its earlier [reviewer calibration](reviewer-calibration.json) failed. These probes do not reproduce the separate [advocate audit](../backend/app/agents/courtroom.py), the entire trial graph or hosted Groq.

**Date comparison.** The numbered claim checker sees the exercise date and passage text, without full edition metadata. We deliberately injected known wrong-era passages to measure the standalone check. For the same decisions we separately computed what the existing [date eligibility function](../backend/app/rag/temporal.py) would disallow before verification. This is a deterministic scenario, not another 100 runs or proof that every live submission has a reliable date.

**Scoring.** Positive means the proposal should be accepted. Precision is TP/(TP+FP), recall is TP/(TP+FN), F1 is 2TP/(2TP+FP+FN). False acceptance uses all invalid decisions and false rejection uses all valid decisions. Unavailable reviews are counted separately. The cited-semantic subset includes the 20 positive, 20 irrelevant and 10 contradictory examples only. It omits date mismatches, invalid identifiers and uncited probes.

## 3. Citation findings

| Probe | Expected | Accepted | Rejected | Correct |
| --- | --- | ---: | ---: | ---: |
| Supported | Accept | 19 | 1 | 19/20 |
| Genuine, irrelevant | Reject | 0 | 20 | 20/20 |
| Invalid test ID | Reject | 0 | 20 | 20/20 |
| Wrong era | Reject | 19 | 1 | 1/20 |
| Uncited | Reject | 0 | 10 | 10/10 |
| Cited contradiction | Reject | 2 | 8 | 8/10 |
| **All decisions** | | **40** | **60** | **78/100** |

All 100 probes returned decisions. The first gate stopped 20 invalid keys before semantic review. The remaining 80 reached claim verification. Rejections include unused citations, so a blocked example alone does not prove the model correctly explained the problem. Of the 20 irrelevant passages, 19 were rejected as unused. See [raw outcomes](citation-results.jsonl), [decision ledger](citation-decisions.csv) and [metrics](citation-summary.csv).

| Condition | TP / FP / TN / FN | Precision | Recall | F1 | False acceptance | False rejection |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| Observed checks, n=100 | 19 / 21 / 59 / 1 | 47.5% | 95.0% | 63.3% | 26.25% | 5.0% |
| Cited semantic subset, n=50 | 19 / 2 / 28 / 1 | 90.5% | 95.0% | 92.7% | 6.67% | 5.0% |
| Date-screen scenario, same 100 | 19 / 2 / 78 / 1 | 90.5% | 95.0% | 92.7% | 2.50% | 5.0% |

**Error analysis.** All 20 pairs received identical outcomes for the 2025 and 2022 questions. The only rejection among wrong-era probes was also rejected at the eligible date as unused. No pair demonstrated sensitivity to the date change. The local structured reviewer receives numbered passages without the complete source metadata. The existing eligibility check would block these particular future sources, raising the calculated result to 97/100 on this same set. This workload deliberately overrepresents temporal mismatches. The calculation is not a measured improvement in hosted accuracy.

- **08-contradiction** turned the alternatives in the indexed BNS 114 passage into simultaneous requirements. The checker accepted it.
- **18-contradiction** reversed who would fail without evidence in the indexed BSA 105 passage. The checker accepted it.
- **20-supported** applied the competency condition in the indexed BSA 124 passage. The verifier marked the supporting citation unused. Have a second reviewer assess this paraphrase and all labels before publication.

**Priorities for follow-up.** Require reliable date and edition metadata before treating a source as applicable. If the relevant date is unknown, flag the uncertainty. Distinguish substantive, procedural and evidentiary timing. Test amendments and transitional cases separately. Add independent examples testing alternatives, negation, burden reversal and omitted exceptions. Evaluate fixes on unseen pairs and compare the same frozen inputs with Groq before generalising beyond this local component.

## 4. Reproduction

Use the [backend setup](../docs/installation.md) with the audited Chroma collection, local MiniLM, Ollama and the recorded Llama 3 weights. Keep provider secrets and tracing disabled. The experiment uses the application version above and Python scripts in this folder. Run from the backend directory with its virtual environment active.

```powershell
$env:LLM_PROVIDER = 'ollama'
$env:OLLAMA_MODEL = 'llama3:latest'
$env:LLM_MODEL = 'llama3:latest'
$env:OBSERVABILITY_ENABLED = 'false'
$env:LANGSMITH_TRACING = 'false'
python ../submission/robustness.py
python ../submission/citation_experiment.py
python ../submission/summarize_batches.py
```

The citation runner resumes an existing ordered ledger. A completed ledger prevents duplicate inferences. For an independent run, use a separate copy of the experiment folder without the results ledger, preserve script line endings and retain the original files. The summariser needs no model and recomputes the statistics from the archived data. The two original input files are retrieval-audit.json and retrieval-comparison.csv.
