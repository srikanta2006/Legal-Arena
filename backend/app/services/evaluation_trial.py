"""One isolated three-round trial. No benchmark labels or source register here."""
from datetime import date
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.schemas import CaseCreate, FinalVerdictOutput, JudgeOutput

Provider = Literal["ollama", "groq"]
Side = Literal["prosecution", "defence"]
Status = Literal["completed", "abstained", "timeout", "failed"]


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid")


class TrialRequest(Contract):
    case: CaseCreate
    as_of: date
    provider: Provider
    model: str = Field(pattern=r"^[a-zA-Z0-9._:/-]+$")
    affirmative: Side
    index_sha256: str


class Submission(Contract):
    argument: str = Field(min_length=1)
    cited_chunks: list[str]
    retrieved_chunks: list[str]

    @model_validator(mode="after")
    def grounded(self):
        if not set(self.cited_chunks).issubset(self.retrieved_chunks):
            raise ValueError("Unretrieved citation")
        return self


class Round(Contract):
    number: int
    prosecution: Submission
    defence: Submission
    evaluation: JudgeOutput


ABSTENTIONS = {
    "Insufficient relevant authority.",
    "Undecided on the disputed facts.",
    "Insufficient support for a definitive finding.",
}


class TrialResult(Contract):
    status: Status
    registration: UUID | None = None
    rounds: list[Round] = Field(default_factory=list)
    verdict: FinalVerdictOutput | None = None
    error: Literal["quota", "provider", "index_mismatch", "verification", "trial_error",
                   "worker_error", "deadline"] | None = None

    @model_validator(mode="after")
    def integrity(self):
        if self.status in ("completed", "abstained"):
            if self.error or not self.registration or not self.verdict or not self.verdict.verdict.strip():
                raise ValueError("Missing trial output")
            if ([r.number for r in self.rounds] != [1, 2, 3]
                    or [i.round_number for i in self.verdict.round_impacts] != [1, 2, 3]
                    or self.verdict.decisive_round not in (1, 2, 3)):
                raise ValueError("Incomplete judicial record")
            if (self.status == "abstained") != (self.verdict.verdict.strip() in ABSTENTIONS):
                raise ValueError("Incorrect disposition status")
        elif not self.error or self.verdict or self.rounds:
            raise ValueError("Invalid failure record")
        return self


def configure(req):
    from app.config import settings
    settings.LLM_PROVIDER = req.provider
    if req.provider == "groq":
        if not settings.GROQ_API_KEY and not (settings.OPENAI_API_KEY or "").startswith("gsk_"):
            raise ValueError("Groq credential unavailable")
        settings.LLM_BASE_URL = "https://api.groq.com/openai/v1"
        settings.GROQ_MODEL = req.model
    else:
        settings.OLLAMA_MODEL = req.model
        if (settings.LLM_BASE_URL or "").startswith("https://"):
            settings.LLM_BASE_URL = None


def conduct(req: TrialRequest) -> TrialResult:
    from app.agents.courtroom import public_turn
    from app.graph.debate_graph import _new_run
    from app.rag.retriever import retrieve
    from app.services.case_service import create_case
    from app.services.llm import get_llm

    case = create_case(req.case)
    evidence = {}

    def counsel(side):
        def turn(state):
            key = (side, state["round_number"])
            evidence[key] = []

            def search(query, **kwargs):
                docs = retrieve(query, as_of=req.as_of, **kwargs)
                evidence[key] = [d.metadata["chunk_id"] for d in docs]
                return docs

            return public_turn(get_llm(), state, side, search,
                               assigned_answer="yes" if side == req.affirmative else "no")
        return turn

    graph = _new_run(prosecution_agent=counsel("prosecution"), defence_agent=counsel("defence"))
    final = graph.invoke(dict(case_facts=case.facts, legal_question=case.legal_question,
                              applicable_laws=case.applicable_laws, round_number=1, max_rounds=3))

    def submission(row, side):
        return Submission(argument=getattr(row, side + "_argument"),
                          cited_chunks=[s.metadata["chunk_id"] for s in getattr(row, side + "_sources")],
                          retrieved_chunks=evidence[side, row.round_number])

    rounds = [Round(number=row.round_number, prosecution=submission(row, "prosecution"),
                    defence=submission(row, "defence"), evaluation=row.evaluation)
              for row in final["debate_history"]]
    verdict = final["final_verdict_details"]
    status = "abstained" if verdict.verdict.strip() in ABSTENTIONS else "completed"
    return TrialResult(status=status, registration=case.case_id, rounds=rounds, verdict=verdict)


def run_worker(req):
    from langsmith import tracing_context
    from app.config import settings
    from app.graph.nodes import PrivacyError
    from app.rag.citations import CitationError
    from app.rag.seed import load_sections
    from app.rag.vectorstore import get_vectorstore
    from app.services.llm import ProviderLimitError, ProviderUnavailable
    from audit_benchmark import check_index

    try:
        configure(req)
        if settings.EMBEDDING_PROVIDER != "chroma_default":
            raise ValueError("Local embeddings required")
        actual = check_index(load_sections(), get_vectorstore().get(include=["documents", "metadatas"]))
        if actual != req.index_sha256:
            raise ValueError("Index mismatch")
    except Exception:
        return TrialResult(status="failed", error="index_mismatch")
    try:
        with tracing_context(enabled=False):
            return conduct(req)
    except ProviderLimitError:
        reason = "quota"
    except ProviderUnavailable:
        reason = "provider"
    except (PrivacyError, CitationError):
        reason = "verification"
    except Exception:
        reason = "trial_error"
    return TrialResult(status="failed", error=reason)


if __name__ == "__main__":
    import contextlib
    import sys

    import os
    import json
    from app import observability as obs
    from app.observability.storage import writer
    context = json.loads(os.environ.get("COURT_TRACE", "{}"))
    with contextlib.redirect_stdout(sys.stderr), writer(), obs.scope(**context):
        result = run_worker(TrialRequest.model_validate_json(sys.stdin.buffer.read()))
    sys.stdout.buffer.write(result.model_dump_json().encode())
