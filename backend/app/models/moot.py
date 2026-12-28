"""The resumable courtroom contains only the case and verified public artifacts."""
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field, computed_field

from app.models.issues import Submission
from app.models.schemas import Case, PublicRound, ReviewedVerdict, Source

Side = Literal["prosecution", "defence"]


class Start(BaseModel, extra="forbid"):
    case_id: str
    side: Side


class Argument(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    premise: int = Field(ge=1, strict=True)
    authority: int | None = Field(default=None, ge=1, strict=True)
    application: str = Field(min_length=6, max_length=600)
    conclusion: str = Field(min_length=3, max_length=300)
    response: Literal["challenge", "qualify", "concede"] = "challenge"
    challenge: Literal["threshold", "scope", "evidence", "conflict", "consequence"] = "threshold"


class Move(BaseModel, extra="forbid"):
    revision: int = Field(ge=0, strict=True)
    argument: Argument | None = None


class Authority(BaseModel):
    issue: str
    rule: str
    sources: list[Source]


class Speech(BaseModel):
    side: Side
    argument: str
    sources: list[Source]
    irac: Submission | None = None


class Session(BaseModel):
    case: Case
    side: Side
    facts: list[str]
    authorities: list[Authority]
    history: list[PublicRound] = Field(default_factory=list)
    current: list[Speech] = Field(default_factory=list)
    verdict: ReviewedVerdict | None = None
    revision: int = 0

    @computed_field
    @property
    def next_turn(self) -> str:
        if self.verdict:
            return "complete"
        if len(self.history) == 3:
            return "verdict"
        return ("prosecution", "defence", "judge")[len(self.current)]
