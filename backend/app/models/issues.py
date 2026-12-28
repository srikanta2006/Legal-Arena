from typing import Literal
from pydantic import BaseModel, ConfigDict, Field


class ElementFinding(BaseModel):
    group: str
    condition: str
    authorities: tuple[str, ...] = Field(min_length=1)
    required: bool
    status: Literal["supported", "contradicted", "disputed", "missing", "unverified"]
    fact: int | None = Field(default=None, ge=1)
    context: tuple[int, ...] = ()
    limitation: str | None = None


class Submission(BaseModel):
    """Only published claims and references. Premise numbers are scoped to the case."""
    model_config = ConfigDict(extra="forbid", frozen=True)
    turn: str
    issue: str
    rule: str
    authorities: tuple[str, ...] = Field(min_length=1)
    premise: int = Field(ge=1)
    premise_status: Literal["stipulated", "disputed", "recorded"]
    application: str | None
    hypothesis: str | None = None
    conclusion: str
    responds_to: str | None
    opposing_premise: int | None = Field(ge=1)
    response: Literal["opening", "challenge", "qualify", "concede", "unanswered"]



class Comparison(BaseModel):
    status: Literal["opening", "distinct", "similar", "repeat", "review"]
    similarity: float | None = None
    prior_round: int | None = None


class IssueRecord(BaseModel):
    submissions: dict[str, Submission] = Field(default_factory=dict)
    stage: str
    stipulated: list[int]
    contested: list[int]
    gaps: dict[str, str]
    concessions: list[str]
    novelty: dict[str, Comparison]
    applications: dict[str, Comparison]
    evidence_gaps: list[int]
    next_question: str | None
