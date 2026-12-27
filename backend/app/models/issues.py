from typing import Literal
from pydantic import BaseModel


class Comparison(BaseModel):
    status: Literal["opening", "distinct", "similar", "repeat", "review"]
    similarity: float | None = None
    prior_round: int | None = None


class IssueRecord(BaseModel):
    stage: str
    stipulated: list[int]
    contested: list[int]
    gaps: dict[str, str]
    concessions: list[str]
    novelty: dict[str, Comparison]
    applications: dict[str, Comparison]
    evidence_gaps: list[int]
    next_question: str | None
