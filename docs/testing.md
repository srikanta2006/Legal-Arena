# Verification guide

[Documentation](README.md) / Testing · [CI configuration](../.github/workflows/tests.yml)

Use the [installed environment](installation.md). The local collection and provider runs have different requirements. Never use private case data for tests.

## Backend

From `backend`:

```sh
python -m pytest -q tests
```

The standard suite uses scripted providers. Two optional index checks skip unless explicitly enabled. Run a focused check for a changed component before the full suite.

| Concern | Test files under backend/tests |
| --- | --- |
| Access and retention | `test_security.py`, `test_adaptive_moot.py` |
| Agent privacy and output validation | `test_isolation.py`, `test_boundary_integrity.py` |
| Graph termination and judicial context | `test_stream_contract.py`, `test_history.py` |
| Provider errors and role parity | `test_provider_resilience.py`, `test_shared_engine.py` |
| Dataset, evaluation and resumption | `test_benchmark_v1.py`, `test_evaluation_runner.py`, `test_campaign_workflow.py` |
| Operational data and authorization | `test_observability.py` |

For the audited index on PowerShell:

```powershell
$env:LEGALARENA_LIVE_INDEX="1"
python -m pytest -q tests/test_live_index.py
Remove-Item Env:LEGALARENA_LIVE_INDEX
```

On a POSIX shell use `LEGALARENA_LIVE_INDEX=1 python -m pytest -q tests/test_live_index.py`. The tests compare seed and index fingerprints, historical probes and target exclusion after context expansion. A changed corpus needs its own versioned audit.

Optional statement coverage, using the same scope as CI:

```sh
python -m pip install coverage
python -m coverage run --source=app -m pytest -q tests
python -m coverage report --skip-empty --fail-under=85
```

## Frontend

From `frontend` after `npm ci`, with Chrome installed and loopback port 31879 free:

```sh
npm run lint
npm run build
npx --no-install tsc --noEmit
node --experimental-strip-types --test tests/trial.test.mjs
node --test e2e/workspace.test.mjs
```

The [Chrome scenario](../frontend/e2e/workspace.test.mjs) starts a production server and intercepts API requests. It checks responsive views, role and level selection, access errors, dashboard navigation and manual restart. It does not consume live model credits. The [workflow](../.github/workflows/tests.yml) runs on pushes and pull requests. Hosted status should be checked separately.

## Live checks and interpretation

Start a real trial through the [user guide](user_guide.md). Compare three rounds, nine turns and the verdict against the protected timeline. A provider failure should leave an interrupted trial. Use `python measure_observability.py` for paired scripted timing. Avoid running local LLM inference concurrently with heavy index checks on constrained machines.

At [Phase 21](phase21.md) the local suite passed 300 backend tests with 93% application statement coverage. The overhead diagnostic showed a 3.37% median increase. [Phase 19](phase19-results.md) records the earlier baseline. Test pass rates are not measurements of legal accuracy.
