# Phase 19 testing results

Starting revision 2cde8fa. See [Batch 1](phase19-batch1.md) for reproduced defects, input limits and fixes.

| Batch | Local verification |
| --- | --- |
| 1 · API, schemas, retrieval and isolation | 211 baseline tests. After fixes, 256 passed offline with two optional skips. 258 passed with Chroma. |
| 2 · Courtroom and evaluation | Scripted Moot Court sessions for both roles at all three levels. Stream checks at 1, 2, 3 and 6 rounds. Campaign interrupted at job two and resumed to 160 scripted calls. The quota failure stayed in the denominator. Checked 5 development and 15 holdout pairs, dashboard summaries, 12 calibration exercises and rejection after grading drift. |
| 3 · Browser | Production Chrome passed panel collapse, six role/level requests and simulated start failures. Transcript, map, evidence, sample verdict, empty evaluations and registration had no horizontal page overflow at 360, 390, 768, 1280, 1366 and 1920 pixels. Three Node tests, lint, production build and type checking passed. |
| 4 · Resilience and regression | Checked invalid and long retry delays, transient recovery and second throttle. Full local run with Chroma passed 277 tests in 135.26 seconds. The 20-case audit and separate target exclusion probes used the local index. |

Application statement coverage rose from 88% to 92%. Including evaluate, score_evaluation, evaluation_metrics, audit_benchmark, calibrate_reviewer and benchmark_campaign gave 90%. Judge coverage was 91%, graph nodes 96%, retrieval 97% and schemas 100%. Remaining gaps include evaluation_trial (69%), score_evaluation (78%) and courtroom (87%).

## Reproduce

From backend with requirements and coverage installed, run the following in PowerShell. Set LEGALARENA_LIVE_INDEX to 1 only with the audited local collection and embedding model available.

```powershell
$env:LEGALARENA_LIVE_INDEX="0"
python -m coverage run --source=app,evaluate,score_evaluation,evaluation_metrics,audit_benchmark,calibrate_reviewer,benchmark_campaign -m pytest -q tests
python -m coverage report --skip-empty
```

From frontend with Node 22.14 and Chrome installed, leave loopback port 31879 free.

```powershell
npm ci
npm run lint
node --experimental-strip-types --test tests/trial.test.mjs
npm run build
npx --no-install tsc --noEmit
node --test e2e/workspace.test.mjs
```

GitHub Actions runs without the local collection and requires 85% application coverage. Hosted execution is pending. Browser tests use sample review data and intercepted API calls. Backend tests exercise scripted courtroom flows separately. The campaign verifies orchestration and accounting. It provides no estimate of live provider quality, legal accuracy, throughput or production capacity.
