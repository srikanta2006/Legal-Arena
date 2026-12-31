# System architecture

[Documentation](README.md) / Architecture · [Source diagrams](assets/diagrams/README.md)

LegalArena separates the public court record from each advocate's private work. A browser may watch an automated run or supply one side of a Moot Court session. Both use the same advocate and judge adapters. Evaluation workers use the same graph with extra historical constraints.

![System layers and stores](assets/diagrams/01-system.svg)

## From registration to a verdict

![Successful simulation sequence](assets/diagrams/02-sequence.svg)

1. The [client](../frontend/src/app/page.tsx) collects facts, a legal question, jurisdiction and law labels. FastAPI validates a [CaseCreate](../backend/app/models/schemas.py). The response body contains the public record. Its separate access credential travels in a header.
2. The [stream route](../backend/app/api/streaming.py) checks access, takes a concurrency slot, assigns an execution ID and sets a deadline. A second start is rejected unless the prior trial ended and a rerun was requested.
3. A fresh [LangGraph invocation](../backend/app/graph/debate_graph.py) filters the input to facts, question, applicable laws, round and round limit. Title, credentials and other application data stay outside that projection.
4. Each [adapter](../backend/app/graph/nodes.py) constructs a typed input. Each advocate works with a read-only corpus and its own memory. A published argument and its verified sources become public court state. The judge appends a round record.
5. The SSE adapter selects committed node outputs from the internal event stream. The [browser reader](../frontend/src/components/secureTrial.ts) sends the credential in a fetch header, buffers incomplete frames and updates the transcript. Streaming raw token fragments could expose rejected drafts.
6. After the final round the judge reviews the complete record. The server holds the verdict until graph completion. A terminal error leaves a partial record. An explicit restart creates a fresh execution. Disconnecting cannot withdraw an already dispatched provider call.

![Debate control flow](assets/diagrams/03-state.svg)

The browser requests three rounds. The simulation route accepts one through six. Failures can interrupt any node. An abstention is a completed judicial result. A timeout or missing verdict is a technical failure.

## Three execution paths

| Path | Unit of progress | Recovery and boundaries |
| --- | --- | --- |
| Simulation | Whole graph invocation | Current tab keeps published events. Refresh can leave an interrupted snapshot. No server replay of old turns. |
| [Moot Court](moot_court.md) | One validated move | SQLite revision and lease protect each step. Rebuild public state from the checkpoint. A new graph executes that move. |
| [Evaluation](evaluation.md) | One scheduled case, role and repeat | A subprocess receives a neutral case, assigned polarity, model and historical date. The parent seals results and resumes pending jobs against the same plan. |

## Data ownership

| Location | Data | Lifetime |
| --- | --- | --- |
| Browser session storage | Tab history, public snapshots, case and Moot credentials | Until removed or tab session ends |
| [In-memory registry](../backend/app/services/case_service.py) | Cases, token digests, status, latest trial ID | Default 24 hours or earlier restart |
| Graph closures | Side-specific structured memory | Current invocation only |
| [Moot SQLite](../backend/app/services/moot_store.py) | Accepted turns, revision, digest, lease and usage counts | Default seven inactive days |
| Chroma | Chunks, embeddings and provenance derived from curated PDFs | Rebuild explicitly for corpus or embedding changes |
| Evaluation files | Plans, checkpoints, review packets and summaries | Operator managed |
| [Event SQLite](../backend/app/observability/storage.py) | Validated operational metadata | Default 30 days with explicit deletion support |

## Design choices and trade-offs

- **Typed graph nodes** make round boundaries and permitted updates testable. Changing a state field requires checking projections, public schemas, SSE and the client reducer.
- **Shared provider adapter** centralizes deadlines, transient retries and structured output transport. Model behaviour can still differ. [Agent design](agent_design.md) describes application-level checks.
- **Local hybrid retrieval** combines semantic search and literal provisions. Scoring lexical candidates on each request is practical for this collection. A substantially larger corpus would require profiling.
- **Separate services** let the Next.js client and FastAPI server run independently. Set the public API origin at frontend build time and the CORS allowlist on the backend.
- **SQLite and process-local admission** keep a local demonstration simple. Use one backend worker. Multiple workers would need shared credentials, case state, counters and atomic reservations.
- **Bounded telemetry** keeps operational writes off the main execution path. Drop warnings indicate incomplete measurements. See [monitoring](observability.md).

For failure handling, trust boundaries and exact contracts see [security](security.md), [API reference](api_reference.md) and [limitations](limitations.md).
