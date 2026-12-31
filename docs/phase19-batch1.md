# Phase 19 · Batch 1

## Baseline and scope

The starting revision is 2cde8fa. All 211 pre-existing backend tests passed. Three Node transcript tests and ESLint passed. Production compilation and TypeScript failed because the dashboard read calibration_recorded without declaring it in its run type. The backend already emits this boolean. Adding that field restored both checks.

A production Next.js server and FastAPI started on temporary loopback ports. HTTP requests succeeded on the home page, health endpoint and evaluation API. An unknown Moot token returned 404 against a newly initialized temporary SQLite database. Headless Chrome rendered one real saved case at #evaluations with zero page errors. The browser harness routed the evaluation request to the temporary API port. This was a rendering smoke check. Browser interaction coverage is scheduled in Batch 3.

## Reproduced defects and changes

| Priority | Reproduction | Outcome after correction |
| --- | --- | --- |
| P1 | Compile the new evaluation page | Run type includes calibration status |
| P1 | Return a source with an added private metadata key from either simulated advocate | Graph rejects the source before public events and uses reconstructed catalog entries |
| P1 | Request zero, negative or excessive debate rounds | Stream route rejects invalid requests before graph creation |
| P2 | Register whitespace, oversized values, unknown fields or a user-selected ID | Schema validates and normalizes values before storage |
| P2 | Send a string revision to the help endpoint | Help and move now both require strict integer revisions |
| P2 | Submit a boolean or numeric string as a score or extra model fields in a public output | Invalid outputs fail schema validation |

The new API tests first reproduced 14 failures. One was normalization of titles in concurrent requests, without evidence of ID collisions. The first combined boundary run then reproduced five failures across both advocates, score coercion and draft validation.

The initial input policy allows 300 characters for the title, 50,000 for facts, 2,000 for the question, 150 for jurisdiction and up to 50 law labels of 300 characters each. Empty law lists remain supported for unknown authorities. Jurisdiction remains free text for state and local names. The stream accepts one through six rounds, default three. These are engineering limits and can be revisited in Phase 20.

## Reproduction

The live-index run passed 258 tests. A separate run with an empty Chroma directory passed 256 and skipped the two opt-in index checks. The 20 public probes retained mapped coverage and matched the audited index. A second set of 20 searches excluded every target PDF hash including expanded passages. This checks exact source exclusion only. It cannot rule out model memorization or independently reproduced text.

Line coverage increased from 88% to 92% for app and from 87% to 89% when including the runner, scorer, metrics and audit scripts. The latter excludes the calibration and campaign scripts pending Batch 2. Evaluation API coverage rose from 51% to 93% and claim verification from 68% to 91%.

Use the backend environment from the backend directory. The two live collection tests require the existing locally seeded Chroma collection, cached embeddings and the audited snapshot. They do not call a courtroom provider or write benchmark results.

```powershell
python -m pytest -q tests
$env:LEGALARENA_LIVE_INDEX = "1"
python -m pytest -q tests/test_live_index.py
python -m coverage run --source=app,evaluate,score_evaluation,evaluation_metrics,audit_benchmark -m pytest -q tests
python -m coverage report --include="app/*"
```

Coverage is optional. During this baseline it was installed only in the ignored pytest cache, as was Playwright Core for the local Chrome check. From frontend run the following commands with Node 22.14 or compatible tooling.

```powershell
node --experimental-strip-types --test tests/trial.test.mjs
npm run lint
npm run build
./node_modules/.bin/tsc.cmd --noEmit
```

The checks use synthetic private markers, mock reviewer decisions and controlled concurrent sessions. They cannot guarantee that arbitrary model paraphrases always preserve privacy. Edition dates, expert legal review and the full provider campaign remain distinct from these software checks.
