# Troubleshooting

[Installation](installation.md) · [API](api_reference.md) · [Testing](testing.md)

Start with the first failing boundary. Record the request ID and safe code. Keep case contents, credentials and raw headers private.

| Symptom | Check and recovery |
| --- | --- |
| Python cannot import app | Run from `backend`. Confirm `python -m pip --version` points to the intended environment. Run `python -m pip check`. |
| Seeding fails at enable_truncation | Run `python -m pip show chromadb tokenizers`. The isolated install encountered Chroma 1.5.9 with tokenizers 1.0.1. Reinstall the repository requirements in a clean environment to use the verified 0.23.2 tokenizer. |
| Seed reports a PDF mismatch | Check the original file and manifest against the tracked revision. Do not change the expected digest just to pass the check. |
| Health works but no legal evidence appears | Check the server working directory, embedding configuration and `CHROMADB_DIR`. Build a fresh collection and run the live-index tests. If the authority is missing, inspect source coverage. |
| Browser cannot reach API | Open the health endpoint directly. Match the exact browser origin including port to `ALLOWED_ORIGINS`. Check `NEXT_PUBLIC_API_URL` and rebuild after changing it. |
| Ollama unavailable | Run `ollama list`. Start the local server if necessary and verify the exact model tag. Remove incompatible cloud base URLs. Check available memory. |
| Groq quota exhausted | Stop repeated submissions. Wait for the provider reset. A deliberate provider switch requires reconfiguration, a restart and a new trial. Never merge results across models. |
| HTTP 404 or 410 for a saved case | Check the original tab and correct credential type. Expiry and backend restarts invalidate in-memory cases. A remaining Moot checkpoint can still be opened with its session token. |
| HTTP 409 for a move | Fetch the latest checkpoint and revision. If a worker is still active, wait. A help request also advances the revision. |
| HTTP 429 | Follow Retry-After when present. Distinguish client limits, global slot exhaustion and provider quota. |
| Trial pauses or stream drops | Inspect case status. Read published turns before deliberately restarting. A new execution may consume more credits. Do not treat a partial transcript as a verdict. |
| Dashboard has no runs | Evaluation reads saved campaigns. Ordinary simulations appear in Monitor. Check the selected split, run and time window. |
| Operator view is unavailable | Check the feature switch and separate backend token, then restart. Owners can select their saved trial without operator access. |
| Token totals absent or partial | Check `TOKEN_USAGE_TRACKING` and the reported call count. Some responses lack metadata. A missing value cannot be interpreted as zero. |
| Metrics stale or resume refused | Check code, manifest, plan and review hashes. Keep earlier artifacts intact. Use a fresh run name when inputs differ. |
| Browser tests fail before launch | Install Chrome, build the frontend, check port 31879 and run from `frontend`. |

If a live provider fails during review, switch to the explicitly labelled sample walkthrough in [the demonstration guide](demonstration.md).
