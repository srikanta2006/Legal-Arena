# Phase 21 · Observability

## Open the monitor

After starting a trial, open **Monitor** in the workspace navigation or visit `/#monitor`. Select a trial from this tab. Its case credential or Moot session authorizes the view. The browser displays the trial mode and a short execution ID. Select a history row to see the recorded operations. A rerun is a different execution. The monitor refreshes every 30 seconds while visible. A manual refresh can take another write interval to reflect new events.

The optional operator view is disabled by default. To enable it, set `OBSERVABILITY_DASHBOARD_ENABLED=true` and supply a unique random `OBSERVABILITY_OPERATOR_TOKEN` of at least 32 characters through the backend environment. Never use a provider key. Restart the server and enter that credential in **Monitor → Operator**. Use HTTPS outside local development. Lock the view when finished. The operator credential is held in React state and is cleared on lock or navigation away from the monitor. Never put it in frontend environment variables, logs, screenshots, URLs or git.

## Reading the numbers

* Overview groups starts by UTC day. Filters apply to the trials in the selected rolling period. A model filter selects whole trials containing that model. System API errors and current capacity use are independent of the trial filters.
* A running or paused session without a recorded terminal event is labelled unfinished. Inferring current compute usage from an unfinished checkpoint would overcount. Active slots report server-local admissions, excluding separate CLI evaluation workers.
* Execution timelines use event timestamps. Bars compare measured duration. Parent operations include their child calls, so adding every bar would double count. P50 is the median and P95 uses nearest rank. The overall timing sample includes measured completions and abstentions. Moot sessions span user pauses and do not report overall latency. Turn measurements exclude human thinking time.
* Calls are synchronous courtroom chat generations. Embeddings have separate retrieval timing. Provider metadata is captured once per model response before parsing. Input, output and total counts are accumulated independently. Totals are partial when only some calls report usage. A dash indicates missing data. There is no billing estimate.
* A transport retry and a draft correction are separate events. Verification includes claim review and the Boolean premise and application checks. Errors count events across layers, so one failure can appear more than once. Operational checks do not establish legal correctness. Use Phase 18 for benchmark quality.
* Retrieval reports count unique authorities within each search after selection and expansion. A document returned by two searches counts twice. Evidence chunks include additional passages. No queries, facts, prompt contents or document text are retained.
* Evaluation runs use a shortened plan fingerprint as a filter and an independent execution ID per job. Worker telemetry writes to the dedicated SQLite store without changing the worker's JSON stdout. Existing trial results are not backfilled. Existing resume safeguards against changed code fingerprints remain in effect.

## API and privacy

Both routes are read-only, rate limited and return no-store responses. Send either the pair of headers `X-Case-ID` and `X-Case-Token`, the `X-Moot-Session` header, or an operator bearer credential. Access to an execution requires the same authorization as its overview.

| Route | Purpose |
| --- | --- |
| GET /api/observability/overview | One consistent report including outcomes, agent, provider, retrieval and reliability summaries and paginated history |
| GET /api/observability/trials/{debate_id} | Authorized operations ordered by timestamp, 500 records at a time |

Overview parameters are days (1–90), mode, level, provider, status, model, campaign, offset and limit (1–50). Timeline accepts offset. Reports use a bounded window of 25,000 events. Truncation is flagged and can exclude trials whose start lies outside that window. Reduce the date range when necessary. No raw-log endpoint exists.

Events use a strict Pydantic schema. Identifiers are operational references, never authorization credentials. Only allowlisted correlation metadata and the execution deadline enter private contexts. Existing automatic tracing restrictions remain in place. The telemetry stream does not collect request bodies, headers, model messages, credentials, retrieval queries or strategy memory.

## Storage and operations

Defaults are listed in backend/.env.example. JSON events go to the application logger. A bounded background queue stores events in backend/data/observability.sqlite3 when run from backend. The default queue capacity is 2,000 and the normal flush interval is two seconds. Trial completion wakes the writer. Shutdown requests a final flush. The default retention is 30 days with periodic expiry. Explicit case and Moot deletion remove linked telemetry and block pending writes. Console log retention is controlled by the operator separately. Restrict filesystem and log access to trusted operators.

Telemetry is best effort. An unavailable store or saturated queue can lose events. The monitor reports drops observed in the current server process. Earlier processes and independent workers do not share that counter. If the store cannot clear records, a deletion request can fail safely and should be retried. Never point OBSERVABILITY_DB at the Moot checkpoint database. Use local storage and a single backend worker as in Phase 20.

Set OBSERVABILITY_ENABLED=false to disable telemetry collection and monitor reads. Set TOKEN_USAGE_TRACKING=false to omit usage counts while retaining call timing. The dashboard flag controls operator access only. Keep third-party tracing off.

## Reproduction

From backend run `python -m pytest -q tests` using the project Python environment. Set LEGALARENA_LIVE_INDEX=1 for the audited Chroma collection. Use `python measure_observability.py` for ten paired three-round runs with fixed 25 ms model stand-ins, a warm-up and a temporary database. This is a local comparison of collection enabled and disabled within the instrumented graph. It excludes provider variability and final database shutdown time.

From frontend run `npm run lint`, `npm run build`, `node --experimental-strip-types --test tests/trial.test.mjs` and `node --test e2e/workspace.test.mjs`. The Chrome test uses simulated API responses. Verify live provider usage independently.

## Local verification

The final suite passed 300 backend tests including both live-index checks. Statement coverage reached 93% across the application, 98% for the event module and 95% each for the dashboard API, metrics and storage. Lint, production TypeScript build, three Node tests and the Chrome workflow passed. The Chrome workflow uses simulated responses. Backend authorization and rollups were also tested against temporary SQLite databases.

The paired diagnostic measured median completion times of 290.02 ms with collection disabled and 299.79 ms enabled. That is a 3.37% increase on this workload. All 308 expected events were stored including warm-up. This is not a production capacity estimate.

A separate Lalita Kumari smoke trial ran through FastAPI TestClient, local Llama 3 and the existing Chroma collection in 198 seconds. The protected overview and timeline showed one completed trial with 50 events, nine courtroom turns, a final verdict and no drops. Prosecution and defence each made seven calls. Judicial work including the verdict made eleven. All 25 calls reported tokens, with 15,979 input and 1,934 output tokens. Six searches yielded 36 authority selections and 102 chunks. The timeline contained one rejection. This process started before adding dedicated Boolean premise and application checks and inner correction counters. Those additions passed regression tests separately. Cloud token accounting was not verified live.
