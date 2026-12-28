# IRAC and counterargument tracking

The strongest result was traceability. All 24 submissions in each IRAC run matched the published rule, source IDs and numbered record fact. All 20 response links per run matched the preceding opponent and premise. A link records the intended target. It does not establish that counsel answered it correctly.

## Design

The model selects a retrieved rule and fact, writes a public application and conclusion, and identifies a challenge, qualification or concession. The server assigns turn and premise IDs and binds sources. The issue record stores these public fields per side. Failed review leaves a null application and an open conclusion. The judge can lower scores for missing applications and inspect earlier counterarguments without access to private drafts or retrieval queries.

Local Ollama with `llama3:latest` generated new fictional facts in four predefined topic areas. The same model argued and judged the simulations. The topics and questions were known during development. The facts and baseline results stayed sealed until the first IRAC code was frozen. No trials were discarded. Each version ran three rounds per case through the API. The baseline was `abe40d8`. The frozen backend Python file hash list had SHA-256 `BE3F75E5A6DD1C23E5EB10E156034BCE7D55CDB09C575A7D69EAB59D97348A8E` before and after the blind run.

The [blind comparison](IRAC_BLIND.json) and [subsequent regression comparison](IRAC_REGRESSION.json) contain the selected records, public submissions, metadata and verdicts. Both use the same baseline and input file. The regression cases were known during revision. The outputs contain unsupported claims and are unsuitable for legal guidance.

| Measure | Baseline | Blind IRAC | Regression |
|---|---:|---:|---:|
| Trials reaching final record | 4/4 | 4/4 | 4/4 |
| Rounds | 12 | 12 | 12 |
| Sourced submissions | 24 | 24 | 24 |
| Explicit applications | 9/24 | 5/24 | 9/24 |
| Answers to explicit challenges with applications | 5/16 | 2/16 | 5/16 |
| Linked responses with applications, including first defence reply | unavailable | 3/20 | 8/20 |
| Repeated issue and premise pairs | unavailable | 9 | 0 |
| Cross-side first-paragraph matches | 0 | 20 | 0 |
| Application pairs at cosine similarity of at least 0.84 | 0/7 | 0/2 | 0/6 |

Opening matches count pairs, including shared rules. The regression added a premise when revisiting a rule, which affects this text metric. The few comparable applications give little evidence of semantic novelty. A published application can still be wrong. The paired baseline uses the new cases, so the older four-case benchmark is not a control for this run.

## Manual review

| Case | Baseline | Blind IRAC | Regression |
|---|---|---|---|
| Statue relocation | Assumed the return deadline had been missed. | Treated asking permission as consent. | Asserted theft without establishing a taking. |
| Detention | Drew conclusions about the arrest from a later release. | Abstained without explaining the missing conditions. | Discussed suspicion but left the necessity analysis weak. Both sides labeled the same conclusion a challenge. |
| Assembly | Addressed noise measurements but omitted alternatives. | Gave a speech conclusion without weighing alternatives. | Considered the complaint but omitted contrary measurements and alternatives. |
| Identity | Mentioned the alibi but assumed investigators ignored it. | Repeated the question as a negative finding. | Addressed footage and noise but gave limited treatment to identifications and competing accounts. |

The generated detention record omitted the intended penalty range and included a magistrate's decision. The assembly record included stray text. Both were retained unchanged. No independent legal assessor graded the outcomes.

The regression rotated issues and fact pairs, checked selected unsupported inferences, and reviewed complete fallback arguments. After the regression, tests were added or extended for rejecting generic word overlap and identical conclusions labeled as challenges. These last checks and a stale-record reset were not included in the live totals.

## Reproduction

From `backend`, use `python draw_irac.py new.json` to generate another set locally. To replay the published cases, save the top-level `cases` object from the blind JSON as the manifest instead. Run `python benchmark_blind.py new.json --output before --port 8011` against the baseline, then repeat with a new directory and the other server. Compare using `python compare_blind.py new.json before after results.json`. Each run registers four synthetic cases. A fresh draw should be kept hidden until changes are frozen.
