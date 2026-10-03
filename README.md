# LegalArena 🏛️

LegalArena is an adversarial multi-agent AI system designed for automated legal reasoning, argumentation, and verdict generation. It simulates a courtroom environment where autonomous AI agents act as Prosecution, Defence, and Judge to debate and resolve legal questions based on provided facts and precedents.

## 🎯 The Problem

Legal analysis is traditionally a manual, time-consuming process prone to confirmation bias. When tackling a legal question, it's critical to understand both the strongest arguments *for* and *against* a position.

LegalArena automates this adversarial process. By forcing two distinct AI agents (Prosecution and Defence) to actively argue against each other over multiple rounds, and employing a third impartial AI (Judge) to moderate, score, and evaluate those arguments, LegalArena surfaces a much more rigorous, well-tested legal analysis than a single LLM prompt could ever produce.

## 🏗️ Architecture

LegalArena uses a **Cyclical State Graph** architecture powered by **LangGraph**. The debate flows in continuous rounds:
1. **Prosecution**: Constructs offensive legal arguments and retrieves supporting case law.
2. **Defence**: Rebuts the prosecution and constructs alternative legal interpretations.
3. **Judge (Mid-Trial)**: Evaluates the round, assigns scores, and demands clarifications for unresolved issues.
4. **Final Verdict**: After the maximum number of rounds is reached, the Judge synthesizes the entire debate into a final verdict, identifying the decisive legal issue and what ultimately turned the case.

### Core Components
- **Strategy Memory**: Agents maintain isolated cross-round memory to adjust their strategies dynamically based on the opponent's arguments and the Judge's feedback.
- **Mid-Trial Interventions**: The Judge actively steers the debate by asking questions that both agents must address in the subsequent round.
- **RAG Pipeline**: Agents pull from a local ChromaDB vector database containing embedded legal texts and precedents to ground their arguments in actual law, avoiding hallucinations.

## 🛠️ Technology Stack

- **Backend**: Python, FastAPI, LangChain, LangGraph
- **Frontend**: Next.js 14, React, Tailwind CSS v4
- **Database / RAG**: ChromaDB (Vector Store), OpenAI Embeddings (`text-embedding-3-small`)
- **LLM Engine**: OpenAI (`gpt-4o-mini`) via LangChain

## 🚀 Installation & Setup

### Prerequisites
- Python 3.10+
- Node.js 18+
- OpenAI API Key

### 1. Clone the Repository
```bash
git clone https://github.com/srikanta2006/Legal-Arena.git
cd Legal-Arena
```

### 2. Backend Setup
```bash
cd backend
python -m venv .venv
# Activate the virtual environment
# Windows: .venv\Scripts\activate
# Mac/Linux: source .venv/bin/activate

pip install -r requirements.txt

# Set your API Key
echo "OPENAI_API_KEY=your_api_key_here" > .env
```

### 3. Frontend Setup
```bash
cd ../frontend
npm install
```

## 🎮 How to Run

You must run both the backend API and the frontend UI concurrently.

**Start the Backend:**
```bash
cd backend
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

**Start the Frontend:**
```bash
cd frontend
npm run dev
```

Open your browser and navigate to `http://localhost:3000`. Use the interface to initialize a new case by providing the facts and the legal question. The debate will automatically stream in real-time.

## 📚 Adding Legal Documents (RAG)

To empower the agents with specific case laws or statutes:
1. Add your legal texts (PDFs, TXT, or Markdown) into the `data/judgments/` or `data/landmark_cases/` directories.
2. Use the ingestion script to process and embed these documents into the local ChromaDB vector store:
```bash
cd backend
python -m scripts.ingest_data
```
The agents will automatically retrieve and cite these newly added documents in future debates.

## 🤖 How the Agents Work

- **Prosecution Agent**: Prompted to maximize the probability of guilt/liability. It actively searches the vector store for precedents where similar facts led to a conviction or liability.
- **Defence Agent**: Prompted to maximize the probability of innocence/non-liability. It actively seeks exceptions, mitigating circumstances, and precedents that resulted in acquittals.
- **Judge Agent**: Prompted with strict neutrality. It holds no memory of its own bias, acting purely as a state-evaluator. It demands logical coherence and penalizes fabricated citations.
