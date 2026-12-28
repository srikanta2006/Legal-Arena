# LegalArena Development Tracker

LegalArena is an adversarial multi-agent AI system for automated legal reasoning, argumentation, and verdict generation. 
*Note: This README is currently being used to track development progress. It will be updated into proper documentation at the end of the project.*

---

## Shared courtroom engine

The configured Groq and Ollama clients use the same evidence selection, argument checks, challenge tracking, round scoring and verdict review. Provider settings control transport and model choice. Results can differ between models. The engine is for educational simulations and requires independent review.

Set `LLM_PROVIDER` in `backend/.env` to `ollama` or `groq`. Use `OLLAMA_MODEL=llama3:latest` and `GROQ_MODEL=openai/gpt-oss-120b` for separate model choices. Supply `GROQ_API_KEY` only through the environment for cloud runs. Leave `LLM_BASE_URL` unset to use provider defaults. Select local embeddings separately for offline use.

From `backend`, refresh the index with `python -m app.rag.seed` using the same embedding configuration as the server. Run `python -m pytest -q tests`. To repeat the [eight-case evaluation](docs/SHARED_COURTROOM_BENCHMARK.md), start `python -m uvicorn app.main:app --host 127.0.0.1 --port 8011` and run `python benchmark_scenarios.py --output .pytest_cache/trials` in a second backend terminal. Choose a fresh output directory per run. This creates eight case records in the configured database.

## Moot Court

Choose **Enter Moot Court**, fill in the case details, then select prosecution or defence for three rounds. **New case** defaults to AI simulation. With the backend running and the legal index populated, try **Use sample facts**. Select **Argue** on your turn.

### Adaptive Moot Court

Pick a level at registration. Both sides use the same scoring rubric. The opponent and judge receive public submissions and verified evidence. Their inputs exclude assistance level, help requests, draft reviews and usage counters.

| Level | Available help | Your submission |
| --- | --- | --- |
| Guided | Four steps, reading prompts, vocabulary, rule lookup, hints and opt-in draft review | Choose a fact, inspect a rule and write the application and conclusion yourself |
| Assisted (default) | Search retrieved passages and ask the model to identify a relevant rule | Independently develop your position and reply |
| Expert | Manual lookup by case name or statutory citation | Write a brief of up to 3,500 characters, select up to eight facts and attach up to five passages |

Guided and Assisted use one sentence per field, up to 54 words combined. In Expert, write complete sentences with your conclusion last. Select the main fact first in record order. The system tracks the first supported legal statement and the primary premise in the single public IRAC summary. All selected facts are referenced in the public brief. Enter citations separately in all modes. If no authority is available, restrict your submission to factual observations.

Help uses bounded AI selection from the case's retrieved rules and a set of coaching prompts. It does not offer open-ended legal advice or compose a submission. Review sends your draft to the configured model only when requested. Normal submission also requires model verification. The application persists aggregate request counts, never private coaching transcripts or rejected drafts. Check your provider's retention settings before using sensitive material. The report highlights the lowest combined scoring category for practice. Scores carry no assistance penalty.

The optional `level` on `POST /api/moot` is `guided`, `assisted` or `expert`. Existing sessions default to Assisted. Use the session header for both additional endpoints. Send `query` to `POST /api/moot/library` for literal citation lookup. Send `revision`, `action` (research, hint or review) and optional `question` to `POST /api/moot/help`. Only review takes a `draft`. Each successful request for help returns a fresh session revision without consuming the human turn. Expert submissions use `submission`, `premises` (one-based fact numbers), `citations` (library chunk IDs) and optional `question` and `response`.

The same judge evaluates both parties for validity, coherence and precedent support. Each round is worth 30 points. The final report shows your scores and strongest point. Educational use only. Model review may reject a sound argument, miss an error or produce an incomplete reply. Use fictional or anonymized facts.

Each accepted turn is saved to SQLite at `MOOT_DB`. Refresh the same tab to resume. Unsaved drafts are lost on refresh or leaving the editor. Use the case library to reopen another trial within the tab. The database retains the record and public submissions until manually cleared. Protect the file and use a persistent volume on a single backend host. This mode uses a bearer token in tab storage and has no account recovery or automatic retention policy.

Register through `POST /api/cases`, then send `case_id` and `side` to `POST /api/moot`. Pass the returned token in `X-Moot-Session` for `GET /api/moot` and `POST /api/moot/advance`. Send the latest revision on every move and include an argument only on the human turn. A 409 means the turn is leased or stale. Reload the last checkpoint before retrying. A crashed worker's lease expires after ten minutes.

### Light workspace

Open **Workspace → New case** or choose a mode on the landing page. Registration covers facts, participation and review. The courtroom provides collapsible panels, a public transcript, a searchable evidence reader and a round-specific argument map. The built-in watch example is illustrative and uses a historical excerpt from the curated corpus. Live trials use their own sources.

The library uses browser session storage for that tab's case records, public AI simulation snapshots and Moot Court access tokens. Refreshing during an AI stream interrupts it. Reopening the saved record never starts another paid run. Removing an entry forgets the local link or snapshot and leaves server checkpoints untouched. Closing the tab can lose access. Configure `NEXT_PUBLIC_API_URL` before building the frontend when the API is hosted separately.

The reasoning baseline is tagged `reasoning-pre-moot-v1`. Moot Court reuses its advocate and judge nodes. The human editor supplies structured public arguments and never receives private strategy or retrieval queries.

## 🚀 Progress Tracking

- [x] **Phase 1 — PROJECT INITIALIZATION**
  - Git repository & monorepo structure
  - Python backend & Next.js frontend scaffolding
  - FastAPI `/health` endpoint and minimal landing page
- [x] **Phase 2 — CASE MANAGEMENT**
  - Case models, Pydantic schemas, basic CRUD endpoints
- [x] **Phase 3 — DEBATE STATE**
  - LangGraph central state design
- [x] **Phase 4 — SINGLE LEGAL AGENT**
  - Generic Legal Agent foundation (analysis, retrieval, argument construction)
- [x] **Phase 5 — LEGAL RAG SYSTEM**
  - Document ingestion pipeline, ChromaDB vectorstore, Embeddings & Retriever
- [x] **Phase 6 — TEST RAG BEFORE AGENTS**
  - Evaluation of the retrieval relevance on a curated dataset
- [x] **Phase 7 — PROSECUTION AGENT**
  - Isolated prosecution argument construction
- [x] **Phase 8 — DEFENCE AGENT**
  - Isolated defensive argument construction
- [x] **Phase 9 — JUDGE AGENT**
  - Structured argument evaluation and scoring
- [x] **Phase 10 — LANGGRAPH DEBATE LOOP**
  - Connect agents into a cyclical state graph
- [x] **Phase 11 — STRATEGY MEMORY**
  - Cross-round memory for Prosecution & Defence
- [x] **Phase 12 — MID-TRIAL JUDGE INTERVENTION**
  - Mid-round clarifications and judicial observations
- [x] **Phase 13 — FINAL VERDICT**
  - Final legal reasoning summary & "What turned the case"
- [x] **Phase 14 — BACKEND STREAMING**
- [x] **Phase 15 — FRONTEND SETUP & CHAT UI**
  - Next.js scaffolding, Case input form, and Chat interface for Debate Log
- [x] **Phase 16 — LIVE DEBATE EXPERIENCE**
  - Stream completed turns after [citation verification](docs/rag_design.md#citation-verification). Raw model tokens stay private.
- [x] **Phase 17 — MOOT COURT MODE**
  - Play either side against AI with resumable turns, evidence checks and judicial scoring
- [x] **Phase 17.1 — ADAPTIVE MOOT COURT**
  - Guided, Assisted and Expert levels with a separate learning report
- [ ] **Phase 18 — EVALUATION SYSTEM**
  - Implement evaluation system for agent performance
- [ ] **Phase 19 — TESTING**
  - Comprehensive end-to-end testing
- [ ] **Phase 20 — SECURITY AND RELIABILITY**
  - Security and reliability enhancements
- [ ] **Phase 21 — OBSERVABILITY**
  - Tracing and telemetry
- [ ] **Phase 22 — DOCUMENTATION**
  - Final architectural and user documentation
- [ ] **Phase 23 — DEPLOYMENT**
  - Deployment configuration

---

## 💻 Quick Setup Reminders

### Backend
```bash
python -m venv .venv
# Activate venv
pip install -r backend/requirements.txt
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

See [Local statutory corpus and retrieval tests](docs/rag_design.md#local-statutory-corpus) for the separate ChromaDB setup and benchmark.
