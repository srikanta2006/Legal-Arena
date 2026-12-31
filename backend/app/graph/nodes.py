"""Private turns run without inherited graph callbacks or runtime access."""
from contextvars import Context
from app import observability as obs
import logging
from copy import deepcopy
from typing import Literal

from langsmith import tracing_context
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from langchain_core.exceptions import OutputParserException

from app.rag.citations import CitationError, judicial_evidence, revision
from app.rag.claims import UnsupportedClaim, ReviewUnavailable
from app.models.issues import Submission
from app.models.schemas import PublicRound, Source, StrategyMemory
from app.services.llm import ProviderLimitError, ProviderUnavailable, deadline
from app.rag.retriever import RetrievalUnavailable


class Turn(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_facts: str
    legal_question: str
    round_number: int = 1
    max_rounds: int = 3
    applicable_laws: list[str] = Field(default_factory=list)
    judge_questions: list[str] = Field(default_factory=list)
    required_clarifications: list[str] = Field(default_factory=list)


class ProsecutionTurn(Turn):
    defence_irac: Submission | None = None
    defence_argument: str | None = None


class DefenceTurn(Turn):
    prosecution_irac: Submission | None = None
    prosecution_argument: str | None = None


class JudicialTurn(BaseModel):
    prosecution_irac: Submission | None = None
    defence_irac: Submission | None = None
    model_config = ConfigDict(extra="forbid")
    case_facts: str
    legal_question: str
    round_number: int = 1
    max_rounds: int = 3
    debate_history: list[PublicRound] = Field(default_factory=list)
    prosecution_argument: str | None = None
    defence_argument: str | None = None
    prosecution_sources: list[Source] = Field(default_factory=list)
    defence_sources: list[Source] = Field(default_factory=list)


class VerdictTurn(JudicialTurn):
    judge_observations: str = ""


def project(schema, state):
    data = {k: deepcopy(state[k]) for k in schema.model_fields if k in state}
    # Keep nested Source objects typed, without sharing mutable input references.
    turn = schema.model_validate(data, strict=True)
    return {k: getattr(turn, k) for k in turn.model_fields_set}


class PrivacyError(Exception):
    """Safe failure without returning a draft, prompt or provider error."""


def protect_argument(argument, *memories, query=None):
    """Reject verbatim copies of private notes and serialized internal fields."""
    def normalize(value):
        return " ".join(value.casefold().split())

    text = normalize(argument)
    if any(tag in text for tag in ("_memory", "retrieval_query", "weaknesses_identified",
                                   "previous_arguments", "unresolved_issues", "successful_arguments",
                                   "<think", "<analysis")):
        raise PrivacyError("Private content in public turn")
    if query and normalize(query) in text:
        raise PrivacyError("Private query in public turn")
    for memory in memories:
        if not memory:
            continue
        for field, values in memory.model_dump().items():
            if field == "cited_authorities":
                continue
            for value in values:
                note = normalize(value)
                if note and (note == text or (len(note) >= 12 and note in text)):
                    raise PrivacyError("Private note in public turn")


def isolated_call(agent, data):
    # Copy only operational identifiers and the deadline, never inherited callbacks.

    context = Context()
    context.run(deadline.set, deadline.get())
    allowed = {"request_id","case_id","debate_id","mode","agent","round","level","campaign_id",
               "operation_id","parent_operation_id","provider","purpose"}
    context.run(obs.current.set, {k:v for k,v in obs.current.get().items() if k in allowed})
    return context.run(private_call, agent, data)


def private_call(agent, data):
    with tracing_context(enabled=False):
        guidance = ""
        for attempt in range(3):
            if attempt:
                obs.emit("correction", attempt=attempt+1)
            token = revision.set(guidance)
            try:
                return agent(deepcopy(data))
            except CitationError as exc:
                obs.emit("rejection", status="failed", error_code=obs.error(exc), attempt=attempt+1)
                # Regenerate only this uncommitted turn. Never feed rejected text
                # or review details into another prompt or into public events.
                logging.getLogger(__name__).warning(
                    "Verification failed (%s), attempt %d",
                    type(exc).__name__,
                    attempt + 1,
                )
                if attempt == 2 or isinstance(exc, ReviewUnavailable):
                    raise
                guidance = (
                    "The evidence did not support the last draft. Narrow the claim to "
                    "one point explicitly stated in a single supplied passage. Avoid "
                    "extra legal conclusions. Separate facts from rules."
                    if isinstance(exc, UnsupportedClaim) else
                    "The last draft failed citation validation. Omit all inline references, "
                    "including from notes. Use only ordinary words and no digits in prose. "
                    "Copy exact passage identifiers only into the dedicated source list."
                )
                if "debate_history" not in data and attempt == 1:
                    guidance = (
                        " Give a factual response to the opposing submission or the "
                        "judge's question. Identify one relevant fact or one missing "
                        "detail from the registered record. Concede any point you cannot "
                        "contest. Use no legal rules, citations, or abbreviations. "
                        "Return an empty sources list for this factual response."
                    )
                    data = {**data, "facts_only": True}
            except (ValidationError, OutputParserException):
                obs.emit("rejection", status="failed", error_code="invalid", attempt=attempt+1)
                # Retry malformed structured replies privately, without echoing raw provider data.
                logging.getLogger(__name__).warning("Invalid structured reply, attempt %d", attempt + 1)
                continue
            except (PrivacyError, ProviderLimitError, ProviderUnavailable, RetrievalUnavailable, TimeoutError):
                raise
            except Exception as exc:
                logging.getLogger(__name__).warning("Turn failed (%s)", type(exc).__name__)
                break
            finally:
                revision.reset(token)
        raise PrivacyError("Agent turn failed")


def advocate(side: Literal["prosecution", "defence"], agent):
    """One closure per side per invocation. Only public fields leave this adapter."""
    schema = ProsecutionTurn if side == "prosecution" else DefenceTurn
    memory_key = side + "_memory"
    memory = None

    def run(state):
        nonlocal memory
        data = project(schema, state)
        # Derive topics and applications exclusively from public submissions.
        history = [r for r in state.get("debate_history", []) if isinstance(r, PublicRound)]
        if history:
            last = history[-1].issue_record
            if last:
                data["agenda"] = {"question": last.next_question, "gap": last.gaps[side],
                                  "contested": last.contested, "stipulated": last.stipulated,
                                  "qualifications": last.concessions}
            data["cited_facts"] = [
                line.partition(" My factual basis — ")[2] for row in history
                for text in (row.prosecution_argument, row.defence_argument)
                for line in text.splitlines() if " My factual basis — " in line]
            data["used_topics"] = [
                line.split(" — ")[-1] for row in history
                for text in (row.prosecution_argument, row.defence_argument)
                for line in text.splitlines() if line.startswith("Challenge ")]
            data["published_points"] = [
                text.split("\n\n", 1)[0] for row in history
                for text in (row.prosecution_argument, row.defence_argument)]
            data["prior_applications"] = [
                line.removeprefix("Application — ") for row in history
                for text in (row.prosecution_argument, row.defence_argument) for line in text.splitlines()
                if line.startswith("Application — ")]
            public = [item for row in history if row.issue_record
                      for item in row.issue_record.submissions.values()]
            if public:
                data["premises"] = [(item.issue, item.premise) for item in public]
        if memory is not None:
            data[memory_key] = memory.model_copy(deep=True)
        result = isolated_call(agent, data)
        next_memory = result.get(memory_key, StrategyMemory())
        if type(next_memory) is not StrategyMemory:
            raise PrivacyError("Invalid private turn")
        sources = result.get(side + "_sources", [])
        if type(sources) is not list or any(type(source) is not Source for source in sources):
            raise PrivacyError("Invalid public sources")
        # Check the complete metadata before any public graph event can be emitted.
        trusted = judicial_evidence({side + "_sources": sources})
        protect_argument(result[side + "_argument"], memory, next_memory)
        memory = next_memory.model_copy(deep=True)
        if result.get("remember_public_argument"):
            memory.previous_arguments.append(result[side + "_argument"].split("\n\n", 1)[0])
        out = {side + "_argument": result[side + "_argument"],
               side + "_sources": [trusted[s.metadata["chunk_id"]] for s in sources]}
        item = result.get(side + "_irac")
        if item is not None:
            if type(item) is not Submission or item.authorities != tuple(
                    source.metadata["chunk_id"] for source in out[side + "_sources"]):
                raise PrivacyError("Invalid public submission")
            for value in (item.issue, item.rule, item.application, item.hypothesis, item.conclusion, item.turn, item.responds_to):
                if value and value not in out[side + "_argument"]:
                    raise PrivacyError("Unpublished field in submission")
        if side + "_irac" in result:
            out[side + "_irac"] = item
        return out

    return obs.turn(side, run)


def judicial(agent, *, final=False):
    schema = VerdictTurn if final else JudicialTurn
    fields = ("final_verdict_details",) if final else (
        "judge_observations", "judge_scores", "judge_questions", "required_clarifications", "debate_history"
    )

    def run(state):
        result = isolated_call(agent, project(schema, state))
        return {key: result[key] for key in fields if key in result}

    return obs.turn("judge", run, final)
