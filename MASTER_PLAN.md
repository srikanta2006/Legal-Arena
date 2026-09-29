# LEGALARENA

## Master Development & Implementation Plan

You are the primary AI software-engineering agent responsible for helping build **LegalArena**, a B.Tech final-year project.

LegalArena is an **adversarial multi-agent AI system for automated legal reasoning, argumentation, and verdict generation**.

The system simulates a legal courtroom using:

1. Prosecution Agent
2. Defence Agent
3. Judge Agent

The two adversarial agents construct opposing arguments using a Retrieval-Augmented Generation (RAG) legal knowledge base. The Judge Agent evaluates their arguments and eventually produces a reasoned verdict.

---

# 1. IMPORTANT DEVELOPMENT RULE

DO NOT attempt to build the entire application in one step.

Build the project incrementally.

For every milestone:

1. Understand the requirement.
2. Create or modify only the required files.
3. Run tests.
4. Fix errors.
5. Verify functionality.
6. Explain what was implemented.
7. Wait for the next milestone unless explicitly instructed to continue.

Do not make large architectural changes without asking.

Do not replace the chosen technology stack unless there is a strong technical reason and the change is explicitly approved.

---

# 2. PROJECT GOAL

Build a production-quality prototype of LegalArena with:

* Multi-agent adversarial debate
* Prosecution Agent
* Defence Agent
* Judge Agent
* LangGraph orchestration
* Cross-round strategy memory
* Legal RAG pipeline
* ChromaDB vector database
* Indian legal documents and judgments
* Structured Judge scoring
* Mid-trial Judge intervention
* Final reasoned verdict
* "What turned the case" summary
* Real-time streaming courtroom transcript
* Next.js frontend
* Moot Court Mode
* Evaluation benchmark

The final system should be suitable for a B.Tech final-year project demonstration and academic evaluation.

---

# 3. FIXED TECHNOLOGY STACK

Use the following stack unless explicitly instructed otherwise.

## Backend

Python

FastAPI

Pydantic

LangGraph

LangChain ecosystem where appropriate

## Agent Orchestration

LangGraph

The debate should be represented as a state graph.

## Vector Database

ChromaDB

## Embeddings

Use a configurable embedding provider.

Do not hardcode the embedding provider.

## LLM

The LLM provider must be configurable through environment variables.

Do not tightly couple the application to a single model.

The architecture should allow switching between models/providers.

## Frontend

Next.js

App Router

TypeScript

Tailwind CSS

Vercel AI SDK for streaming where appropriate

## Deployment

Frontend:

Vercel

Backend:

Render or another suitable service compatible with FastAPI.

Do not depend on deployment-specific functionality during development.

---

# 4. REPOSITORY STRUCTURE

Create a clean monorepo.

Recommended structure:

legal-arena/

```
backend/

    app/

        main.py
        config.py

        agents/
            __init__.py
            prosecution.py
            defence.py
            judge.py

        graph/
            __init__.py
            state.py
            nodes.py
            debate_graph.py

        rag/
            __init__.py
            ingest.py
            embeddings.py
            retriever.py
            vectorstore.py

        models/
            __init__.py
            schemas.py

        services/
            __init__.py
            case_service.py
            debate_service.py

        api/
            __init__.py
            routes.py
            streaming.py

        utils/
            __init__.py

    tests/

    requirements.txt

    .env.example

frontend/

    Next.js application

data/

    statutes/
    judgments/
    landmark_cases/

docs/

    architecture.md
    agent_design.md
    rag_design.md
    evaluation.md

README.md

AGENTS.md

.gitignore
```

---

# 5. AGENTS.md

Create an AGENTS.md file at the repository root.

It must contain the following rules:

* LegalArena is an adversarial multi-agent legal reasoning system.
* Do not expose private reasoning between Prosecution and Defence.
* Do not fabricate legal citations.
* Every legal source must retain metadata.
* API keys must never be committed.
* Use environment variables.
* Prefer modular architecture.
* Use Pydantic schemas for structured communication.
* Write tests for important components.
* Do not introduce unnecessary dependencies.
* Do not rewrite the architecture without approval.
* Keep frontend and backend independently deployable.
* Do not implement the whole project in one step.
* Do not expose chain-of-thought.
* Store only the final argument/relevant structured reasoning artifacts required by the application.
* LegalArena is a research/educational system and should not present itself as a substitute for professional legal advice.

---

# 6. DEVELOPMENT PHASES

Build the project in the following order.

---

# PHASE 1 — PROJECT INITIALIZATION

Tasks:

1. Initialize Git repository.
2. Create monorepo structure.
3. Create Python virtual environment.
4. Create backend requirements.
5. Initialize FastAPI.
6. Initialize Next.js frontend.
7. Configure TypeScript.
8. Configure Tailwind.
9. Create .env.example.
10. Create README.
11. Create AGENTS.md.
12. Add basic health-check endpoint.

Backend endpoint:

GET /health

Expected response:

{
"status": "ok"
}

Frontend should have a minimal landing page.

Do not implement agents yet.

Run backend and frontend independently.

---

# PHASE 2 — CASE MANAGEMENT

Create a basic case model.

Example:

Case:

* case_id
* title
* facts
* legal_question
* jurisdiction
* applicable_laws
* created_at

Create Pydantic schemas.

Implement:

POST /api/cases

GET /api/cases/{case_id}

The first working flow should be:

User submits case

↓

Backend validates case

↓

Case is stored

↓

Case ID returned

No database is required initially unless necessary.

Use a clean abstraction so persistent storage can be added later.

---

# PHASE 3 — DEBATE STATE

Create the central LangGraph state.

The state should contain information such as:

case facts

legal question

current round

prosecution argument

defence argument

retrieved prosecution authorities

retrieved defence authorities

judge observations

scores

strategy memory

debate history

final verdict

Do not store private chain-of-thought.

Store structured outputs and application-relevant information only.

Example conceptual state:

DebateState

```
case_facts
legal_question
round_number

prosecution_argument
prosecution_sources
prosecution_memory

defence_argument
defence_sources
defence_memory

judge_observations
judge_scores

debate_history

final_verdict
decisive_factor
```

Use strongly typed schemas.

Write unit tests for state creation and state transitions.

---

# PHASE 4 — SINGLE LEGAL AGENT

Before implementing adversarial agents, create one generic Legal Agent.

Responsibilities:

1. Understand case facts.
2. Identify relevant legal issues.
3. Retrieve relevant legal authorities.
4. Construct a legal argument.
5. Cite authorities.
6. Identify weaknesses in an argument.

Do not yet implement the full debate.

Input:

Case

Output:

Structured legal analysis.

The output should contain:

* legal issues
* argument
* authorities
* statutory provisions
* assumptions
* weaknesses

Do not allow unsupported citations.

---

# PHASE 5 — LEGAL RAG SYSTEM

Build the RAG pipeline.

The proposed knowledge base should support:

* Indian legal judgments
* IPC provisions
* CrPC provisions
* landmark Supreme Court decisions

The source documents must retain metadata.

Metadata should include fields such as:

* case_name
* court
* year
* citation
* section
* document_type
* source
* document_id

Pipeline:

Documents

↓

Document parsing

↓

Cleaning

↓

Chunking

↓

Metadata attachment

↓

Embeddings

↓

ChromaDB

↓

Retriever

↓

Relevant authorities

Do not blindly embed entire documents.

Implement configurable:

* chunk size
* chunk overlap
* top_k

Create a retriever abstraction.

Example:

retrieve(query, filters=None, top_k=5)

Return structured document chunks with metadata.

---

# PHASE 6 — TEST RAG BEFORE AGENTS

Create a small legal document dataset first.

Do NOT start by ingesting thousands of documents.

Use a small curated dataset to verify the architecture.

Create retrieval tests.

For each test:

Input:

legal question

Expected:

relevant legal authority should appear in top-k results.

Measure:

* retrieval relevance
* citation metadata correctness
* duplicate retrieval
* irrelevant retrieval

Only proceed when RAG works reliably.

---

# PHASE 7 — PROSECUTION AGENT

Create:

agents/prosecution.py

The Prosecution Agent should:

1. Analyze the case.
2. Independently retrieve legal authorities.
3. Construct a prosecution argument.
4. Cite relevant authorities.
5. Identify weaknesses in the defence.
6. Maintain strategy memory across rounds.

Important:

The Prosecution Agent must NOT receive the Defence Agent's private reasoning or retrieval queries.

It may receive only the information explicitly exposed through the debate protocol.

---

# PHASE 8 — DEFENCE AGENT

Create:

agents/defence.py

The Defence Agent should:

1. Analyze the case independently.
2. Independently retrieve legal authorities.
3. Construct a defence argument.
4. Cite relevant authorities.
5. Identify weaknesses in the prosecution argument.
6. Maintain strategy memory across rounds.

Important:

The Defence Agent must NOT receive the Prosecution Agent's private reasoning or retrieval queries.

Maintain information isolation.

---

# PHASE 9 — JUDGE AGENT

Create:

agents/judge.py

The Judge Agent receives:

* case facts
* prosecution argument
* defence argument
* cited authorities
* relevant structured debate information

The Judge should evaluate:

1. Legal validity
2. Logical coherence
3. Precedent support

Use structured scoring.

Example:

{
"prosecution": {
"legal_validity": 0-10,
"logical_coherence": 0-10,
"precedent_support": 0-10
},

```
"defence": {
    "legal_validity": 0-10,
    "logical_coherence": 0-10,
    "precedent_support": 0-10
}
```

}

The Judge should also produce:

* observations
* weaknesses
* clarifying questions
* issues requiring further argument

Do not ask the Judge to reveal hidden chain-of-thought.

Use concise structured explanations.

---

# PHASE 10 — LANGGRAPH DEBATE LOOP

Now connect the agents.

Initial graph:

START

↓

Case Analysis

↓

Prosecution Round

↓

Defence Round

↓

Judge Evaluation

↓

Continue Debate?

YES → Next Round

NO → Final Verdict

Example:

START
↓
PROSECUTION
↓
DEFENCE
↓
JUDGE
↓
┌───────────────┐
│ More rounds?  │
└───────┬───────┘
YES│NO
│
▼
PROSECUTION
│
▼
DEFENCE
│
▼
JUDGE
│
▼
FINAL

Initially implement 2-3 rounds.

Make the number of rounds configurable.

---

# PHASE 11 — STRATEGY MEMORY

Implement cross-round strategy memory.

Each adversarial agent should maintain its own memory.

Prosecution memory:

* previous arguments
* cited authorities
* concessions
* weaknesses identified
* unresolved issues
* successful arguments

Defence memory:

* previous arguments
* cited authorities
* concessions
* weaknesses identified
* unresolved issues
* successful arguments

Memory must be isolated.

The purpose is to prevent repetitive arguments and allow strategies to evolve.

---

# PHASE 12 — MID-TRIAL JUDGE INTERVENTION

The Judge should be able to intervene.

Example:

Round 1

↓

Judge identifies unresolved legal issue

↓

Judge asks clarification

↓

Round 2 agents address that issue

This should be represented explicitly in the LangGraph state.

Example:

judge_questions

judge_observations

required_clarifications

---

# PHASE 13 — FINAL VERDICT

After the configured number of rounds:

Judge generates:

1. Final verdict
2. Legal reasoning summary
3. Strongest prosecution argument
4. Strongest defence argument
5. Key authorities
6. Decisive issue
7. "What turned the case" summary

The "what turned the case" component should identify the single most decisive argumentative or legal shift in the debate.

Do not expose hidden chain-of-thought.

Return a concise evidence-grounded explanation.

---

# PHASE 14 — BACKEND STREAMING

Implement real-time streaming.

The frontend should be able to receive events such as:

case_started

round_started

prosecution_started

prosecution_token

prosecution_completed

defence_started

defence_token

defence_completed

judge_started

judge_token

judge_completed

round_completed

verdict_started

verdict_completed

debate_completed

Use an appropriate streaming mechanism supported by FastAPI and the frontend architecture.

Keep the event protocol typed and documented.

---

# PHASE 15 — NEXT.JS COURTROOM UI

Create the courtroom interface.

Main sections:

1. Case information
2. Prosecution panel
3. Defence panel
4. Judge panel
5. Debate timeline
6. Round indicator
7. Scores
8. Legal authorities
9. Final verdict

Arguments should appear progressively as they stream.

The interface should clearly distinguish:

PROSECUTION

DEFENCE

JUDGE

Do not make the UI excessively complicated initially.

Prioritize functionality.

---

# PHASE 16 — LIVE DEBATE EXPERIENCE

Connect frontend to streaming backend.

Flow:

User enters case

↓

Case created

↓

Start Debate

↓

Round 1

↓

Prosecution streams

↓

Defence streams

↓

Judge streams

↓

Scores update

↓

Round 2

↓

...

↓

Final verdict

↓

What turned the case

The user should be able to watch the entire debate as a courtroom transcript.

---

# PHASE 17 — MOOT COURT MODE

Implement a mode where the human replaces one adversarial agent.

Two modes:

Mode A:

Human = Prosecution

AI = Defence

Judge = AI

Mode B:

Human = Defence

AI = Prosecution

Judge = AI

The human argument should be evaluated using the same Judge rubric.

The Judge should evaluate:

* legal validity
* logical coherence
* precedent support

The human argument should not receive special treatment.

---

# PHASE 18 — EVALUATION SYSTEM

Create a benchmark of documented Indian legal cases.

Target:

20 cases

Across:

* criminal law
* constitutional law
* multiple case types

For every benchmark case store:

* case facts
* legal question
* actual court outcome
* relevant authorities
* expected legal issue

Run LegalArena against the benchmark.

Measure:

1. Verdict accuracy
2. Argument quality
3. Retrieval relevance
4. Citation correctness
5. Judge consistency

Create an evaluation script.

Example:

python evaluate.py

Output:

cases_evaluated

verdict_accuracy

retrieval_relevance

citation_accuracy

average_argument_score

---

# PHASE 19 — TESTING

Create tests for:

Backend API

RAG retrieval

Agent output schemas

State transitions

Agent isolation

Judge scoring

Debate termination

Streaming events

Frontend components

Evaluation pipeline

Important test:

Verify that Prosecution cannot access Defence private state.

Verify that Defence cannot access Prosecution private state.

Verify that Judge receives only allowed information.

---

# PHASE 20 — SECURITY AND RELIABILITY

Implement:

* environment variables
* API key protection
* request validation
* input length limits
* error handling
* retry logic
* logging
* rate limiting where appropriate

Never expose:

API keys

private prompts

internal chain-of-thought

sensitive application configuration

---

# PHASE 21 — OBSERVABILITY

Add structured logging.

Log:

case_id

debate_id

round

agent

event

latency

retrieval count

model used

token usage where available

errors

Do not log sensitive/private reasoning unnecessarily.

---

# PHASE 22 — DOCUMENTATION

Create:

docs/architecture.md

docs/agent_design.md

docs/rag_design.md

docs/evaluation.md

README.md

README should explain:

* What LegalArena is
* Problem
* Architecture
* Technology stack
* How to install
* How to run
* How to add legal documents
* How the agents work
* How evaluation works
* Limitations
* Disclaimer

---

# PHASE 23 — DEPLOYMENT

Frontend:

Deploy Next.js application to Vercel.

Backend:

Deploy FastAPI application to a suitable backend host.

Configure environment variables.

Connect frontend to backend.

Test:

* case creation
* debate execution
* streaming
* RAG
* final verdict
* Moot Court Mode

---

# 7. ARCHITECTURAL PRINCIPLES

Follow these throughout development.

## Principle 1 — Modularity

Agents should be independent modules.

RAG should be independent of agents.

Frontend should be independent of backend implementation.

---

## Principle 2 — Provider independence

LLM provider must be configurable.

Do not hardcode a model throughout the codebase.

---

## Principle 3 — Structured outputs

Prefer Pydantic models / typed schemas.

Avoid passing arbitrary strings between every component.

---

## Principle 4 — Agent isolation

Prosecution and Defence should have isolated private contexts.

---

## Principle 5 — Traceability

Every legal claim should ideally be traceable to:

document

chunk

citation

source metadata

---

## Principle 6 — No fabricated authorities

If the system cannot find supporting legal authority, it must say so.

Never invent:

case names

citations

sections

judgments

legal provisions

---

## Principle 7 — No hidden chain-of-thought

Do not expose internal model reasoning.

The application should expose:

arguments

evidence

citations

structured observations

scores

final explanations

---

# 8. DEVELOPMENT WORKFLOW

For every task follow:

PLAN

↓

IMPLEMENT

↓

TEST

↓

DEBUG

↓

DOCUMENT

↓

COMMIT

Do not silently change architecture.

Before adding a dependency, determine whether an existing dependency can solve the problem.

---

# 9. GIT STRATEGY

Use small commits.

Examples:

feat: initialize backend

feat: add case API

feat: add debate state

feat: implement legal retriever

feat: implement prosecution agent

feat: implement defence agent

feat: implement judge agent

feat: implement debate loop

feat: add strategy memory

feat: add streaming

feat: add courtroom UI

feat: add moot court mode

test: add benchmark evaluation

fix: correct judge scoring

Do not make one giant commit containing the entire project.

---

# 10. FIRST TASK

DO NOT BUILD THE ENTIRE APPLICATION.

Start with ONLY:

PHASE 1 — PROJECT INITIALIZATION.

Your first response should:

1. Inspect the current repository.
2. Determine whether files already exist.
3. Propose the exact files that will be created.
4. Initialize the backend.
5. Initialize the frontend.
6. Create AGENTS.md.
7. Create .env.example.
8. Create the FastAPI health endpoint.
9. Create a minimal Next.js landing page.
10. Run both applications/tests.
11. Report any errors.

Do not implement agents, RAG, LangGraph debate logic, Judge, or frontend courtroom UI yet.

After Phase 1 is complete, stop and wait for the next instruction.

---

# 11. DEFINITION OF DONE

LegalArena is considered complete when:

* Three agents work.
* Prosecution and Defence operate adversarially.
* Agent contexts are appropriately isolated.
* Legal RAG works.
* ChromaDB stores/retrieves legal authorities.
* Debate runs through LangGraph.
* Multiple rounds work.
* Strategy memory works.
* Judge evaluates arguments.
* Judge can intervene.
* Final verdict is generated.
* "What turned the case" summary is generated.
* Frontend streams the debate.
* Courtroom UI works.
* Moot Court Mode works.
* Benchmark evaluation works.
* 20 documented cases can be evaluated.
* Application is deployable.
* Documentation is complete.

---

# 12. MOST IMPORTANT INSTRUCTION

Build LegalArena as a real software system, not as a collection of demonstration scripts.

Prioritize:

correct architecture

modularity

testability

traceability

reproducibility

legal-source grounding

clear agent boundaries

clean code

incremental development

Do not optimize for writing the maximum amount of code.

Optimize for building a system that can be understood, tested, demonstrated, and defended as a B.Tech final-year project.
