# Install and run LegalArena

[Documentation](README.md) / Installation

Choose **Explore sample** for a UI walkthrough. Only the frontend is required. Choose **New case** for live generation, which needs both services, a populated legal index and an available model. Allow several minutes for local inference. Do not submit identifiable case details.

## 1. Prepare the checkout

Use Git, Python 3.13, Node 22.14 and npm, matching the [CI workflow](../.github/workflows/tests.yml). For local inference also install Ollama and allow space for its model, Python dependencies, the embedding cache and the legal index. Chrome is needed only for the automated browser suite.

```sh
git clone https://github.com/srikanta2006/Legal-Arena.git
cd Legal-Arena
node --version
npm --version
```

Use a new environment. The alternate Unix commands below are supplied for portability and were not executed on this Windows machine.

**Windows PowerShell** from the repository root:

```powershell
python --version
python -m venv .venv
Set-Location backend
..\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If activation is restricted, use `..\.venv\Scripts\python.exe` in place of `python` for all backend commands. No execution policy change is needed.

**Linux or macOS** from the repository root:

```sh
python3.13 -m venv .venv
cd backend
. ../.venv/bin/activate
python -m pip install -r requirements.txt
```

The clean Windows setup used Chroma 1.5.9 and tokenizers 0.23.2. The dependency list pins the tokenizer because 1.0.1 failed during MiniLM indexing. Check the environment with `python -m pip check`.

## 2. Select one inference provider

Create a private `backend/.env` if missing. Use [the example](../backend/.env.example) as a reference. Replace its OpenAI defaults for local use. Preserve existing files. Process environment variables take precedence over the file. Never commit credentials.

```dotenv
ENVIRONMENT=development
LLM_PROVIDER=ollama
OLLAMA_MODEL=llama3:latest
EMBEDDING_PROVIDER=chroma_default
EMBEDDING_MODEL=all-MiniLM-L6-v2
ALLOWED_ORIGINS=http://localhost:3000,http://127.0.0.1:3000
```

Start the Ollama application, or run `ollama serve` separately if it is not already listening. Run `ollama pull llama3:latest` once, then `ollama list`. The local client defaults to loopback port 11434. Allow internet access for initial model downloads. With the model, dependencies and local embeddings cached, local inference needs no cloud credential.

| Provider | Select | Configure privately |
| --- | --- | --- |
| Ollama | `LLM_PROVIDER=ollama` | `OLLAMA_MODEL=llama3:latest` |
| Groq | `LLM_PROVIDER=groq` | `GROQ_MODEL` and `GROQ_API_KEY` for an available structured-output model |
| OpenAI | `LLM_PROVIDER=openai` | `LLM_MODEL` and `OPENAI_API_KEY` for the selected chat model |

Leave `LLM_BASE_URL` unset for defaults. Do not reuse an Ollama URL with a cloud provider. Selecting a cloud provider sends trial data to it and may incur charges. Check account availability separately. Changing the chat model does not require reindexing. Changing embedding providers or chunking does.

## 3. Build and verify a fresh collection

Run from `backend`. SQLite checkpoints and telemetry initialize automatically. Chroma requires a separate seed step using the repository's PDFs and manifests. For production use [the verified image or manifest builder](deployment.md) instead of the development seed command below.

```sh
python -m app.rag.seed
python evaluate.py --dry-run
```

The audited seed produces **125 records and 288 chunks**. A dry run previews the schedule without model calls. Run [the index checks](testing.md) to verify the contents. Adding IDs does not remove older ones. For a rebuild choose a new empty `CHROMADB_DIR` and point the backend at that directory after validation. Preserve the old directory until the new build passes.

## 4. Start both processes

Backend, in the same environment:

```sh
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Visit [health](http://127.0.0.1:8000/health). Expect `{"status":"ok"}`. This tests HTTP availability only. Keep one backend worker because cases and rate limits are process-local.

Frontend, in a second terminal at the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open [LegalArena](http://localhost:3000). If using another origin, set `NEXT_PUBLIC_API_URL` in `frontend/.env.local` to the backend origin and add the frontend origin to `ALLOWED_ORIGINS`. Restart the services and rebuild the client after public configuration changes. The repository-root example is not read automatically by the two service directories.

## 5. Verify the workflow

1. Open the workspace and choose **Explore sample** in an empty tab. Check the evidence and verdict screens.
2. Choose **New case → Use sample facts → Continue → AI simulation**. Review the record before starting a live trial.
3. Confirm three rounds and a verdict, or inspect a clearly marked failure. Check **Monitor** in the same tab. For administrative access see [operator setup](observability.md).
4. Try **Prosecution** in Guided mode. Inspect an authority and the submission editor. Close the server with Ctrl+C after use.

## Configuration map

| Area | Settings and defaults |
| --- | --- |
| Server | `PROJECT_NAME`, `ENVIRONMENT`, `HOST`, `PORT`, `LOG_LEVEL`. Supply Uvicorn host and port explicitly. |
| Retrieval | `CHROMADB_DIR=./data/chromadb`, `CHUNK_SIZE=1000`, `CHUNK_OVERLAP=200`, `RETRIEVER_TOP_K=5`. Some search paths override the count. |
| Runtime | `MOOT_DB=./data/moot.sqlite3`, `PROVIDER_TIMEOUT_SECONDS=180`, `PROVIDER_RETRIES=1`, `TRIAL_TIMEOUT_SECONDS=1800` |
| Protection | See [security](security.md) for body size, access policy, concurrency, request limits and expiry. |
| Monitoring | See [observability](observability.md) for the database, queue, retention, token collection and operator switch. |

Use [configuration source](../backend/app/config.py) for the complete typed settings. See [troubleshooting](troubleshooting.md) before changing provider or index settings. Public hosting belongs to Phase 23.
