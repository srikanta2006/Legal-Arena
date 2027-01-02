# Deploying LegalArena for a review

[Live site](https://legal-arena-edu.vercel.app) · [API readiness](https://legal-arena-api.onrender.com/health/ready) · [Demonstration](demonstration.md) · [Security](security.md)

Production runs on Vercel Hobby with the Render Free API. Live mode uses Groq. Use only fictional or anonymised exercises. Allow time for a cold start and roughly 8-9 minutes for a three-round trial based on the first hosted observations. Capacity and latency vary. For a walkthrough without model calls, open the [sample courtroom](https://legal-arena-edu.vercel.app/#court) in a fresh tab. A build explicitly marked **Sample preview** disables live submissions.

## Deployment contract

The repository root is the backend Docker context. The image runs a single non-root Uvicorn worker. It builds the public Chroma collection with local MiniLM at image build time. The build requires network access for packages and model weights. Source PDFs are verified against the reviewed manifests. At startup the application checks SQLite writes, the corpus digest, all 288 chunk IDs, texts and metadata, and a retrieval probe before serving. A changed corpus requires a reviewed count update and image rebuild. Never seed a running deployment.

For a manual production installation, run `python -m app.deploy --seed` from backend against a fresh CHROMADB_DIR before starting Uvicorn. Repeat without --seed to verify. Development still supports the original seed command. The application expects the same embedding configuration in both steps.

| Storage | Free web service | Local Compose |
| --- | --- | --- |
| Reviewed public corpus | Restored from image | Restored from image |
| Registered cases and trial admission | Process memory | Process memory |
| Moot checkpoints, telemetry, daily call counts | Temporary SQLite files | Named volume mounted on /state |
| Public evaluation reports | Empty unless separately provisioned | Mount approved reports read-only under /opt/legal/backend/data/evaluations |

[Render Free](https://render.com/docs/free) can spin down and lose writes. A restart can invalidate sessions, reset the local daily counter and erase telemetry. Free hosting cannot guarantee recovery of private records. An image rebuild does not preserve them. Avoid confidential submissions. Retain provider-side free limits. The call counter is a secondary control only.

## Release order

1. Check the backend, frontend and container jobs for the intended GitHub commit. The container job builds with no secrets, starts a production worker, verifies ownership and restarts the container. It uses an Ollama configuration without invoking a model.
2. In Render use New → Blueprint, connect only the Legal-Arena repository and choose the deployment branch containing `render.yaml`. For a private repository, use the signed-in Git provider connection. Select **Free**, avoid paid disks and enter the production origin `https://legal-arena-edu.vercel.app` in ALLOWED_ORIGINS without a trailing slash. Supply GROQ_API_KEY through the private environment field. Keep automatic backend deployment off. If the plan or region is unavailable, stop before enabling billing.
3. Confirm /health/live and /health/ready both return 200. Readiness does not call Groq. A startup failure may prevent either endpoint from responding. Check build logs and the selected commit before retrying. Never paste keys or session tokens into logs.
4. Run the probes below. Only move the frontend to live mode after a successful full cloud trial. In Vercel choose project legal-arena-edu with root directory frontend. Set production NEXT_PUBLIC_API_URL to the exact backend HTTPS origin without a trailing slash and NEXT_PUBLIC_DEMO_ONLY to false. Redeploy the validated revision. These are public build-time values. Keep preview environments in sample mode unless separately authorised.
5. In a clean browser verify preflight, registration, visible streaming, all three rounds, ownership after refresh, verdict and deletion. Confirm that an unrelated origin cannot read protected headers. Verify Guided, Assisted and Expert for each role. Test a human submission and restoration before and after a normal page refresh. A server replacement ends in-memory cases.
6. Check the available aggregate records. To enable operator access, configure OBSERVABILITY_DASHBOARD_ENABLED=true with a separate private OBSERVABILITY_OPERATOR_TOKEN of at least 32 characters. Enter it only through the protected monitor interface. Check one trial timeline and confirm another session cannot read it. Do not expose the token to a frontend build.

## Probes

From backend with dependencies installed, substitute the actual backend origin.

```sh
python deployment_smoke.py https://API-HOST
python deployment_smoke.py https://API-HOST --live
python deployment_smoke.py https://API-HOST --live --contested
```

The first creates and deletes a disposable record with no model usage. The other two consume quota. They check nine ordered turns, the verdict event, completion event and protected status. Check the reasoning and citations separately. A complete stream only verifies transport and structure.

## Operating limits and recovery

- The free profile permits one concurrent simulation. Each attempt including retries consumes one of 60 daily model calls per UTC day. A limit of zero disables the local cap. The 18-second spacing reduces bursts but token demand varies. See [Groq rate limits](https://console.groq.com/docs/rate-limits). A long trial can consume most of a day's configured allowance. A quota error requires waiting for replenishment.
- SSE comments every 15 seconds keep idle streams active when the event loop is responsive. Intermediaries may still close long requests. The frontend connects directly to the backend. Never automatically replay a terminated trial. Proxies are untrusted by default, so users behind one proxy can share a rate bucket.
- For persistent local testing provide ALLOWED_ORIGINS and GROQ_API_KEY privately to `docker compose up --build`. The API listens at 127.0.0.1:8000. Use a trusted HTTPS reverse proxy for a remote browser. Stop the service before backing up the state volume. Store encrypted copies privately, restore into a separate volume and verify expiry, deletion and owner access. Do not commit or publish state.
- To roll back, restore the last verified Vercel preview or build with NEXT_PUBLIC_DEMO_ONLY=true and NEXT_PUBLIC_API_URL=/unavailable. Suspend a failing backend to prevent direct use. Redeploy the previous known-good image with its matching environment. Repeat readiness, registration and a controlled live trial before restoring public access. Verify backups independently. The free host has no durable state rollback.
- Keep main protected by reviewing all checks before merging. A connected Vercel project can rebuild on main changes. Render is released manually. Tag a release only after hosted verification and a recovery drill.
