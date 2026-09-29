# System Architecture - LegalArena

LegalArena is an adversarial multi-agent legal reasoning system designed for legal argumentation, authority retrieval, and judicial evaluation.

## Core Monorepo Layout
- **backend/**: FastAPI application, LangGraph multi-agent debate state machine, RAG pipeline with ChromaDB.
- **frontend/**: Next.js App Router application with interactive Courtroom transcript & control interface.
- **data/**: Legal corpus store (statutes, judgments, landmark cases).
- **docs/**: Architectural specifications and evaluation protocols.
