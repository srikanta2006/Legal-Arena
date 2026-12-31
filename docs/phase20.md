# Phase 20 · Security and reliability

## Operating model

Use one backend process and one worker. Case records, rolling counters and active trial reservations are local to that process. Restarting the backend invalidates simulation credentials and clears those counters. Moving to multiple workers requires shared ownership records, rate counters and atomic reservations. This is anonymous capability access. Anyone with a credential has the corresponding access. There is no user login or account recovery.

Configure the backend from backend/.env.example. Keep secrets on the backend. Only NEXT_PUBLIC_API_URL belongs in frontend configuration. Select LLM_PROVIDER explicitly. Groq and OpenAI use their respective official HTTPS endpoints. Ollama accepts loopback HTTP only. An unrelated cloud credential no longer selects a different provider. The embedding provider is a separate choice. For offline use select ollama and chroma_default and install the local model and index.

Production requires ENVIRONMENT=production, a comma-separated ALLOWED_ORIGINS list of exact HTTPS origins, rate limiting and credentials for selected cloud providers. OpenAPI and interactive API documentation are disabled in production. Terminate TLS at a trusted proxy. Forward client addresses only through trusted proxies. Avoid access logs with query strings, request bodies or credentials. Keep third-party tracing and verbose provider logging off. Restrict filesystem permissions on SQLite and evaluation data. The checkpoint contents and browser history are readable by anyone who controls their storage.

## API migration

1. POST /api/cases returns the same public case body. Read X-Case-Token and X-Case-Expires from the response headers. Keep the token out of case data, URLs, exports and logs.
2. Supply X-Case-Token on GET or DELETE /api/cases/{id}, GET /api/cases/{id}/status, GET /api/debate/stream/{id} and POST /api/moot. Missing and mismatched credentials produce the same 404. Old registrations must be recreated.
3. Read authenticated SSE using fetch. X-Trial-ID identifies an accepted execution. A repeat request is blocked unless the caller explicitly sends rerun=true after termination. A rerun starts round one and can consume more credits. There is no background replay after an interrupted connection.
4. Moot Court returns its own token. Use X-Moot-Session to resume, advance, request help, search or DELETE /api/moot. Deleting the parent while it exists removes linked checkpoints. The separate Moot credential still permits deletion after the parent expires.
5. Before streaming, errors include detail and an error object with code, message, retryable and request_id. After streaming starts, inspect the terminal error event. Keep partial results marked interrupted. Respect Retry-After when present.

## Boundaries and retention

The request body limit defaults to 512 KiB. Existing schema limits still apply. Per-client defaults are 10 registrations per minute, 60 reads per minute, 30 dashboard requests per minute and 3 trial starts per ten minutes. Per-session defaults are 10 moves, 5 help requests and 30 searches per minute. Users behind a common proxy may share a budget. The default server admits one active inference operation. Health checks and the public benchmark summary do not require case credentials.

Case credentials expire after 24 hours by default. Moot checkpoints expire after seven inactive days. Existing SQLite rows are migrated on first database access. Their inactivity clock starts at migration because the old schema has no last-use timestamp. Tokens are stored as digests. Expired records are purged on access and through a five-minute sweep while the server runs. Active leases are respected. Browser records are scoped to the tab, which can outlive a server credential. Use the library deletion action to remove a record early. Benchmark reports and the public legal index are independent of these policies.

The default provider timeout is 180 seconds, with one application retry for transient conditions. The execution budget is 1,800 seconds. Stream cancellation releases the server reservation. An already dispatched synchronous provider call may continue until the provider responds or times out. A disconnected client cannot undo provider usage. Model verification and correction remain independent of transport retries.

## Reverification

Use the commands in [Phase 19](phase19-results.md). Use a temporary SQLite path for manual tests. Check real provider availability separately from deterministic regression tests. Browser tests intercept API requests and use no model credits. The local index checks require the previously audited collection.

## Local results

The full run passed 291 backend tests, including the opt-in Chroma checks. Application statement coverage was 92%. ESLint, production compilation with TypeScript, three Node tests and the Chrome scenario passed. The browser scenario verifies a truncated authenticated stream and a single explicitly confirmed restart. The adversarial Moot fixtures simulate elapsed time between bursts of invalid moves to exercise all six role and level combinations under the default limits.

A separate FastAPI TestClient smoke trial registered the Lalita Kumari sample with local Llama 3 and Chroma. It emitted all nine courtroom turns, one final verdict and a completion event. The protected status read returned completed. The run took 354 seconds while the machine also ran regression tests. This is a functional check, not a latency benchmark. No live cloud comparison or production load test was performed.
