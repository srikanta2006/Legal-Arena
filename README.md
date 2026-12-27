# LegalArena Development Tracker

LegalArena is an adversarial multi-agent AI system for automated legal reasoning, argumentation, and verdict generation. 
*Note: This README is currently being used to track development progress. It will be updated into proper documentation at the end of the project.*

---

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
- [ ] **Phase 17 — MOOT COURT MODE**
  - Implement a mode where the human replaces one adversarial agent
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
