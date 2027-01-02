# LegalArena

[Open LegalArena](https://legal-arena-edu.vercel.app) · [Explore the sample courtroom](https://legal-arena-edu.vercel.app/#court) · [Deployment and recovery](docs/deployment.md)

**Practise Indian legal argumentation in a three-round simulated courtroom.** Watch two AI advocates test competing interpretations, or argue either side yourself. Inspect the evidence, round scores and the judge’s explanation of what turned the case.

[Run locally](docs/installation.md) · [User guide](docs/user_guide.md) · [System design](docs/architecture.md) · [Research](docs/research.md) · [Reviewer walkthrough](docs/demonstration.md) · [All docs](docs/README.md)

![LegalArena courtroom with the case file, opposing submissions and judicial scores](docs/assets/screenshots/05-courtroom.png)

## The problem

A persuasive answer can cite a real provision yet draw a conclusion the passage never supports. In LegalArena, a student can ask which fact matters, how an opponent would challenge it and which authority supports the inference. The system makes the public record available for inspection and can withhold an unsupported turn. Verification can still miss mistakes.

## Choose a way to explore

| Goal | Start here |
| --- | --- |
| See the interface without inference | Open the workspace and choose **Explore sample** in a fresh tab. The watch dispute is a built-in example. |
| Run an AI trial | Choose **New case**, enter anonymized facts, review applicable laws and choose **AI simulation**. |
| Practise advocacy | Choose Prosecution or Defence and select [Guided, Assisted or Expert](docs/moot_court.md). |
| Check legal evidence | Compare submissions in the argument map with passages in the evidence viewer. |
| Assess research results | [Evaluation](docs/evaluation.md) covers 20 historical cases and seven metrics. |
| Inspect execution | [Monitor](docs/observability.md) shows model calls, retrievals, verification and timing. |

## Quick start

Use Python 3.13 and Node.js 22.14 with npm. Start from a fresh clone. For **sample only**, skip directly to the frontend commands. A live local trial also requires Ollama with `llama3:latest`, the Python environment and the seeded index. Initial installation and model downloads need internet access.

```sh
git clone https://github.com/srikanta2006/Legal-Arena.git
cd Legal-Arena
```

**Backend, Windows PowerShell** — with Ollama running, in the repository root:

```powershell
ollama pull llama3:latest
python -m venv .venv
Set-Location backend
..\.venv\Scripts\python.exe -m pip install -r requirements.txt
$env:LLM_PROVIDER="ollama"
$env:OLLAMA_MODEL="llama3:latest"
$env:EMBEDDING_PROVIDER="chroma_default"
..\.venv\Scripts\python.exe -m app.rag.seed
..\.venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

**Frontend** — in a second terminal from the repository root:

```sh
cd frontend
npm ci
npm run dev
```

Open [the workspace](http://localhost:3000/#workspace). The [installation guide](docs/installation.md) covers macOS, Linux, Groq, OpenAI, configuration and checks. Run one backend worker. Keep secrets out of frontend variables.

## Shared courtroom engine

![System architecture](docs/assets/diagrams/01-system.svg)

Next.js and React render the courtroom. FastAPI validates the case and issues an access credential. LangGraph sequences prosecution, defence and judge. The advocates work in separate contexts and respond to published turns. A final judicial step reviews all rounds. Pydantic validates structured records. LangChain connects the configured provider. ChromaDB holds legal passages. SQLite stores Moot Court checkpoints and operational events in separate files.

- [Agent design](docs/agent_design.md) explains challenges, IRAC, private working state and judicial evaluation.
- [Legal RAG](docs/rag_design.md) explains hybrid retrieval and grounding. To add a source, preserve its original file and provenance, prepare and validate the matching manifest record, then build and audit a fresh index. Copying a PDF alone does not index it.
- [API reference](docs/api_reference.md) covers authenticated streaming, session revisions and failure recovery.

## Evidence and limits

At [Phase 21](https://github.com/srikanta2006/Legal-Arena/commit/6d2c994), 300 backend tests passed locally with 93% application statement coverage. This measures software execution. [Historical results](docs/research.md) distinguish the retrieval audit, scripted campaign checks and live model trials. No complete live paired provider comparison is claimed.

| Final decision | Operational trace |
| --- | --- |
| ![Sample verdict](docs/assets/screenshots/11-verdict.png) | ![Local trial timeline](docs/assets/screenshots/18-timeline.png) |

The corpus covers selected Indian provisions and judgments. Outcomes depend on supplied facts, source coverage and model behaviour. Use fictional or anonymized material. Cloud inference sends data to the configured provider. Read [privacy and retention](docs/security.md) and [limitations](docs/limitations.md) before a live trial.

**Educational and research use only.** Simulated findings are not court decisions, predictions or professional legal advice. Consult a qualified professional about real disputes.

[Development roadmap](MASTER_PLAN.md) · [Tests](docs/testing.md) · [Troubleshooting](docs/troubleshooting.md)
