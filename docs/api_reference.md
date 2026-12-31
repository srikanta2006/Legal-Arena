# HTTP API reference

[Documentation](README.md) / API · [Settings](installation.md) · [Security](security.md)

Default origin `http://127.0.0.1:8000`. Use JSON request bodies and `Content-Type: application/json`. Development exposes [OpenAPI](http://127.0.0.1:8000/openapi.json) and [interactive docs](http://127.0.0.1:8000/docs). Production disables both. Never put credentials in a URL. Successful JSON responses are HTTP 200 unless indicated. For applicable quotas see [rate limits](security.md#request-budgets).

## Cases and simulations

| Method and path | Authorization and input | Successful result |
| --- | --- | --- |
| GET `/health` | None | `{"status":"ok"}` |
| GET `/health/live` | None | `{"status":"ok"}` |
| GET `/health/ready` | None | `{"status":"ready"}` or HTTP 503 when storage or the index is unavailable. No provider call. |
| POST `/api/cases` | CaseCreate body | Case plus headers `X-Case-Token` and `X-Case-Expires` |
| GET `/api/cases/{case_id}` | `X-Case-Token` | Case body without a second credential |
| GET `/api/cases/{case_id}/status` | Same | `{"status":"registered","trial_id":null}` before the first simulation |
| GET `/api/debate/stream/{case_id}` | Same. `max_rounds` from 1 to 6, default 3. `rerun` defaults to false. | SSE, with `X-Trial-ID` for the admitted run |
| DELETE `/api/cases/{case_id}` | Same. Wait for an idle case. | 204, also removes associated checkpoints and operational records |

Example case input:

```json
{
  "title": "Borrowed watch exercise",
  "facts": "A lender handed over a watch for one day. The borrower returned it two days later.",
  "legal_question": "What does the handover establish about consent?",
  "jurisdiction": "India",
  "applicable_laws": ["IPC Section 378"]
}
```

[CaseCreate](../backend/app/models/schemas.py) trims text and rejects blank strings and unknown fields. Limits are 300 characters for title, 50,000 for facts, 2,000 for question, 150 for jurisdiction and up to 50 labels of 300 characters. The API permits an empty law list. The form requires a label. The response adds `case_id` and `created_at`.

### Minimal client

The first two requests work without a model. Enable the stream only for an intentional live run. This client retains the credential in memory and prints event names only.

```python
import json
import httpx

case = dict(title="Borrowed watch exercise", facts="The lender handed over the watch.",
            legal_question="What does the handover establish about consent?",
            jurisdiction="India", applicable_laws=["IPC Section 378"])
with httpx.Client(base_url="http://127.0.0.1:8000", timeout=1900) as client:
    registration = client.post("/api/cases", json=case)
    registration.raise_for_status()
    key = registration.json()["case_id"]
    auth = {"X-Case-Token": registration.headers["X-Case-Token"]}
    status = client.get(f"/api/cases/{key}/status", headers=auth)
    status.raise_for_status()
    print(status.json()["status"])
    run_live = False
    if run_live:
        with client.stream("GET", f"/api/debate/stream/{key}", headers=auth) as stream:
            stream.raise_for_status()
            for line in stream.iter_lines():
                if line.startswith("data: "):
                    event = json.loads(line[6:])
                    print(event["event"])
                    if event["event"] in ("error", "debate_completed"):
                        break
```

### Streaming contract

Each frame is a `data: ` prefix, a JSON object and a blank line. A read can split a frame. Use [the fetch reader](../frontend/src/components/secureTrial.ts) as the browser reference. Starting this GET allocates inference resources. Do not prefetch or automatically reconnect.

| Order | Event | Public fields |
| --- | --- | --- |
| First | `case_started` | `case_id` |
| Each advocate | `prosecution_completed`, `defence_completed` | `node` and `data` containing the side's argument and sources |
| Each evaluation | `judge_completed` | Observations, scores, questions, clarifications and optional public issue record under `data` |
| Before subsequent rounds | `round_started` | `round_number` |
| Once after successful execution | `final_verdict_completed` | `data.final_verdict_details` including verdict and round impacts |
| Terminal | `debate_completed` or `error` | Errors carry a safe message, code, request ID and retryability indication |

A connection closing without a terminal event is incomplete. Check status before restarting. Possible simulation states are `registered`, `running`, `completed`, `cancelled`, `timed_out` and `failed`. Explicit `rerun=true` starts over and can incur additional charges. [Stream implementation](../backend/app/api/streaming.py).

## Moot Court

| Method and path | Header and example input | Result |
| --- | --- | --- |
| POST `/api/moot` | `X-Case-Token` and `{"case_id":"<id>","side":"prosecution","level":"guided"}` | `token` and `session` |
| GET `/api/moot` | `X-Moot-Session` from start | Current session |
| POST `/api/moot/advance` | Session header and `{"revision":0}` on a machine turn | One updated session |
| POST `/api/moot/library` | Session header and `{"query":"IPC Section 378"}` | Up to 30 literal matches with source metadata |
| POST `/api/moot/help` | Session header and `{"revision":0,"action":"hint"}` | Updated session, coaching message and optional authority index |
| DELETE `/api/moot` | Session header | 204. Clears the linked checkpoint and trace when present. |

Side is `prosecution` or `defence`. Level is `guided`, `assisted` (default) or `expert`. Session includes a non-secret debate ID, case, level, facts, authorities, side, revision, usage, public history, current speeches, next turn and optional verdict. The next turn is a side, `judge`, `verdict` or `complete`. Use the latest nonnegative integer revision, including after help. A 409 requires reading the saved state before retrying.

Example human move, assuming fact and authority 1 exist and match the record:

```json
{
  "revision": 0,
  "argument": {
    "premise": 1,
    "authority": 1,
    "application": "The lender handed over the watch voluntarily.",
    "conclusion": "The handover supports initial consent.",
    "response": "qualify",
    "challenge": "scope"
  }
}
```

Guided and Assisted accept an application of 6–600 characters and conclusion of 3–300, subject to sentence and combined word checks. The authority is optional for a factual observation. An Expert argument uses `submission` (20–3,500 characters), `premises` (1–8 one-based numbers), `citations` (up to five library chunk IDs), optional `question` (up to 240 characters) and `response`. Do not place formatted citations in prose.

Help accepts `research`, `hint` or `review`. Only review takes an argument-shaped `draft`. Optional questions are limited to 300 characters. Library queries are 2–150 characters. See [level permissions](moot_court.md), [schemas](../backend/app/models/moot.py) and [routes](../backend/app/api/moot.py).

## Evaluation and monitoring

| Method and path | Access | Response |
| --- | --- | --- |
| GET `/api/evaluations` | Public, rate limited | Array of saved run summaries, review state, numeric metrics and case outcomes. Empty array if none. |
| GET `/api/observability/overview` | Owner or operator | Filtered statistics, trial rows, total and truncation flag |
| GET `/api/observability/trials/{debate}` | Same authorization scoped to that debate | Ordered event page, total and truncation flag |

Use `X-Case-ID` plus `X-Case-Token` for a simulation, `X-Moot-Session` for human participation, or an enabled operator bearer credential. The overview accepts `days` (1–90), `mode`, `level`, `provider`, `status`, `model`, `campaign`, `limit` (1–50) and `offset`. Timeline pages use `offset` in increments of 500. See [monitoring](observability.md) for bounded reporting and [evaluation response fields](../backend/app/api/evaluations.py).

## Failure handling

Before streaming, use HTTP status and the safe envelope. Illustrative response:

```json
{"detail":"Case not found.","error":{"code":"CASE_NOT_FOUND","message":"Case not found.","request_id":"<id>","retryable":false}}
```

| Status | Recovery |
| --- | --- |
| 400, 413, 422 | Correct framing, size, schema or the evidence-supported submission. |
| 403, 404, 410 | Check access, mode and expiry. Missing and mismatched case credentials can both yield 404. |
| 409 | Resolve an active run, blocked replay or stale revision. |
| 429 | Respect `Retry-After` where supplied. Provider quota exhaustion may need a later reset. |
| 500, 503, 504 | Keep the request ID. Check configuration, provider and index before manual retry. |

The response header `X-Request-ID` helps correlate server events. Never share raw headers. A terminal SSE error can follow HTTP 200.
