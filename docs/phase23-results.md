# Phase 23 deployment evidence

[Deployment guide](deployment.md) · [Production website](https://legal-arena-edu.vercel.app) · [Release checks](https://github.com/srikanta2006/Legal-Arena/actions/runs/52962009895)

## Scope

This record distinguishes the Vercel browser preview, the local production-mode server calling Groq, and a Linux Docker check. None of these by itself establishes the reliability of an integrated hosted trial. This is an educational simulation. Do not upload private legal records.

## Resource audit

| Environment and workload | Observation |
| --- | ---: |
| Windows Python process after app import | 140 MiB |
| Windows after first local retrieval | 197 MiB |
| Windows unpaced live process peak | 378 MiB |
| Windows paced live process peak | 392 MiB |
| Linux Docker service at readiness | 203 MiB |

Working set and container memory use different accounting. Allow headroom for concurrent operations. The Linux observation covers idle readiness on a GitHub runner. Measure hosted peak memory and cold starts independently.

## Live exercise

Both runs used the public classroom facts in [deployment_smoke.py](../backend/deployment_smoke.py), local Uvicorn with production configuration, MiniLM and Groq openai/gpt-oss-120b. Requests used loopback HTTP. The second run introduced minimum spacing between model requests without changing the argument engine.

| Observation | Unpaced | 18-second interval |
| --- | ---: | ---: |
| First SSE case event | 0.07 s | 0.08 s |
| First argument | 5.79 s | 55.89 s |
| First judicial assessment | 27.33 s | 164.63 s |
| Model attempts | 13 | 29 |
| Terminal event | Provider quota error at 51.70 s | Completed at 506.52 s |

The paced run delivered three ordered sets of Prosecution, Defence and Judge events, one verdict and one completion. Protected status confirmed completion. The fixture was deleted. Model telemetry reported 43,983 tokens and three claim rejections during generation. The probe collected event names and aggregate measurements only. It did not grade legal accuracy or retain submissions.

At this observed call count a fresh 60-attempt daily allowance fits approximately two similar trials before retries or other usage. This estimate is based on one completion. A cap reset on ephemeral storage cannot restore provider quota. For a 15-minute review, start live generation early and use the labelled sample while waiting.

## Verification

- 305 local Python tests passed with the optional index audit enabled. The index verified 125 authorities and 288 chunks in a separate process and the Linux image.
- Lint, production build, three frontend state tests and the production browser test passed locally. The public Vercel preview returned HTTP 200. Chrome showed the sample trial, sample verdict and preview notices for simulation and Moot Court.
- The first Docker probe encountered a connection reset during startup. A bounded retry fixed the probe. At revision 63b441e all three Linux jobs passed. Docker verified health, registration, ownership, deletion and readiness after restart.
- A local production settings drill allowed the specified Vercel origin and rejected a different origin. The operator endpoint rejected unauthenticated access and accepted a temporary private credential. Six Moot sessions covering all side and level pairs were created, restored from a SQLite backup and deleted. No live AI submissions were used in that drill.

## Hosted verification

The tested code was revision 4d428d1 on deploy/phase-23. Render deployed the Docker Blueprint on Free. Vercel Hobby promoted deployment dpl_DwgGiSRTNAMhum6eMRASMLimGBUN with the API origin https://legal-arena-api.onrender.com and demo-only mode disabled.

- The API returned readiness, accepted the exact production origin and denied an unrelated origin. Registration, owner reads, unauthorised denial and deletion passed. Private API docs and unauthorised monitoring returned 404. The public evaluation endpoint returned an empty list.
- The simplified Lalita Kumari API probe streamed nine ordered advocate and judge events, a verdict and completion in 448.81 seconds. The protected status confirmed completion. The probe did not record a legal outcome.
- Chrome submitted the contested watch exercise from the public site. The owner report showed three rounds, 26 calls, 39,608 tokens, six retrievals and an abstention at approximately 527 seconds. Chrome displayed the judgment, deciding issue and transcript. The fixture was deleted with HTTP 204. An abstention is not a decision for either side.
- The Guided Prosecution session accepted a human factual submission. Expert mode denied a coaching request. Owner-scoped overview and timeline reads succeeded. Deleted sessions could no longer resume. The service enforced its shared start limit with HTTP 429 and Retry-After.

The public host uses temporary storage. Use the previous sample deployment as the fallback. A disruptive production rollback, unrestricted operator dashboard and full six-way human trials were outside these release checks. Keep the operator token private and its global dashboard disabled unless needed.
