# Phase 18.4 automated evaluation runner

Run from `backend` with the application environment and the audited local Chroma index. The runner uses case registration and the same three-round graph as the application. No web server is required. Each job has its own process and fresh memory. It uses the provider's existing structured courtroom client, public turn validation and judicial review. Only the CLI supplies an explicit yes or no advocacy assignment and the historical retrieval date. A lawyer may concede contrary evidence.

## Commands

Preview the default development schedule without contacting a provider or registering cases.

```powershell
python evaluate.py --dry-run
```

Run one development trial and check recovery with the same parameters.

```powershell
python evaluate.py --run smoke --case LA-001 --repeats 1 --timeout 600
python evaluate.py --run smoke --case LA-001 --repeats 1 --timeout 600 --resume
```

The default provider is local Ollama. The model defaults to OLLAMA_MODEL or llama3:latest. Groq uses GROQ_MODEL or openai/gpt-oss-120b and requires GROQ_API_KEY in the environment. Keep credentials out of arguments. To compare providers, choose distinct run names. Remove the preview flag only when ready to send public case material and retrieved context to Groq.

```powershell
python evaluate.py --run dev-local --provider ollama --model llama3:latest --swap
python evaluate.py --run dev-groq --provider groq --swap --dry-run
python evaluate.py --run holdout-local --split holdout --swap --dry-run
```

The default is three independent repeats per case and a 1,800-second deadline per trial including startup. Use --case repeatedly within one split to select a subset. The five-case development and fifteen-case holdout schedules are separate. With --swap they contain 20 and 60 trials respectively. The first repeat is primary. Repeats two and three are for stability. The extra swap reverses the affirmative assignment from prosecution to defence. Report it separately. Side assignments are instructions, not a guarantee the model complies. No provider seed is set.

## Checkpoints and reports

Each run writes under the ignored `backend/data/evaluations/<run>/` directory.

- `plan.json` records model, provider, split, jobs, repeat count, roles, timeout, temperature and code, audit, manifest and index fingerprints. Model tags may change upstream. Record provider model revisions separately for published results.
- Each job produces a JSON checkpoint with registration UUID, elapsed time and disposition. Successful trials contain six public submissions, retrieved and cited passage IDs by side and round, judge feedback, scores, round impacts and final ruling. Join chunk IDs to the audited seed for provenance. Queries, private memory, raw provider responses and answer keys are excluded.
- `summary.json` records the assigned denominator, pending count, terminal statuses and failure categories. A completed trial means a validated public verdict was emitted. Explicit abstentions have a separate status. Ambiguous prose and substantive correctness require later scoring.
- Writes use temporary files followed by atomic replacement. Resume validates the original plan and checkpoints. It runs only missing jobs and reconstructs the summary. An interrupted trial restarts from registration. Recorded timeouts and failures stay recorded. Use only one writer per run directory.
- A quota or index mismatch stops the queue. Correct the underlying problem and use the original arguments plus --resume for the remaining jobs. Other failures count and execution continues. A nonzero exit signals pending jobs, errors or an invalid invocation. The runner adds no quality retries. Normal application-level provider backoff and private turn validation remain enabled.

## Interpretation

Use the [evaluation protocol](evaluation.md) and [coverage limitations](benchmark-audit-v1-remediated.md). This is the open-book experiment. Decision dates filter retrieval with available metadata and provisional enactment dates. It cannot certify historical editions or exclude all target exposure. The runner verifies the index against the audited digest before each trial. The closed-target experiment, provider-wide runs and independent accuracy, quality and consistency scoring are separate work.
