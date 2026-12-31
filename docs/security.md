# Security and data lifecycle

[Operating model and migration](phase20.md) · [Endpoint contracts](api_reference.md)

LegalArena grants anonymous access by possession of a credential. A case ID or monitor debate ID alone cannot authorize a read. Store credentials only for the intended tab session. Anyone who obtains them can use them within their scope. There is no account recovery.

## Trust boundaries

- Set provider credentials in the backend environment. Leave cloud endpoints on approved defaults. Local Ollama accepts loopback HTTP. Do not put keys in screenshots, sample requests, client configuration or logs.
- Select explicit frontend origins. Production requires HTTPS origins, rate limiting and applicable cloud credentials. CORS controls browser access. Each protected endpoint also authenticates the supplied credential.
- Keep one worker. Registration and admission counters live in memory. Protect the database files and restrict evaluation directories. Token digests do not encrypt the case text.
- [Agent isolation](agent_design.md#debate-privacy-boundaries) limits application data flow. The configured model still receives its own input. Use anonymous examples and keep external prompt tracing disabled.

## Request budgets

Default settings from [the backend template](../backend/.env.example). Counts use rolling windows. Clients behind one proxy can share a limit.

| Variable | Default | Applies to |
| --- | ---: | --- |
| REGISTER_PER_MINUTE | 10 | Registrations per client |
| READ_PER_MINUTE | 60 | Protected case reads, status and session reads per client |
| TRIALS_PER_TEN_MINUTES | 3 | Simulation and Moot starts per client |
| MOVES_PER_MINUTE | 10 | Advance calls per session |
| HELP_PER_MINUTE | 5 | Assistance per session |
| SEARCH_PER_MINUTE | 30 | Library searches per session |
| REPORTS_PER_MINUTE | 30 | Evaluation and monitoring reads in their respective buckets |
| MAX_CONCURRENT_TRIALS | 1 | Concurrent inference slots across the process |
| MAX_REQUEST_BYTES | 524288 | HTTP body bytes |

A short transient failure can be retried within the deadline. Provider retries are distinct from model output correction. Default request timeout is 180 seconds per provider call, one application retry and 1,800 seconds for the trial budget. A disconnect cannot revoke already consumed model credits.

## Expiry and deletion

The default case lifetime is 24 hours. Moot sessions expire after seven inactive days. The active lease uses the configured trial timeout. Sessions can therefore outlive the in-memory case credential. Use the library removal action for linked deletion before closing the tab. A server restart removes simulations from memory but leaves SQLite checkpoints. The cleanup task runs every five minutes and access checks also enforce expiry.

Deleting an authorized case removes associated checkpoints and operational records. Moot deletion can remove a surviving checkpoint independently. Separate logs, benchmark artifacts, copies and provider retention policies require independent management. For retention configuration see [monitoring](observability.md).
