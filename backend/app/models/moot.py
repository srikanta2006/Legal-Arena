"""The resumable courtroom contains only the case and verified public artifacts."""
from typing import Literal
from uuid import uuid4
from pydantic import BaseModel, ConfigDict, Field, StrictInt, computed_field

from app.models.issues import Submission
from app.models.schemas import Case, PublicRound, ReviewedVerdict, Source

Side = Literal["prosecution", "defence"]
Level = Literal["guided", "assisted", "expert"]


class Start(BaseModel, extra="forbid"):
    level: Level = "assisted"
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


class Brief(BaseModel, extra="forbid", str_strip_whitespace=True):
    submission: str = Field(min_length=20, max_length=3500)
    premises: list[StrictInt] = Field(min_length=1, max_length=8)
    citations: list[str] = Field(max_length=5)
    response: Literal["challenge", "qualify", "concede"] = "challenge"
    question: str = Field(default="", max_length=240)


class Help(BaseModel, extra="forbid", str_strip_whitespace=True):
    revision: int = Field(ge=0, strict=True)
    action: Literal["research", "hint", "review"]
    question: str = Field(default="", max_length=300)
    draft: Argument | None = None


class Move(BaseModel, extra="forbid"):
    revision: int = Field(ge=0, strict=True)
    argument: Argument | Brief | None = None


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
    debate_id: str = Field(default_factory=lambda: uuid4().hex, pattern=r"^[0-9a-f]{32}$")
    level: Level = "assisted"
    usage: dict[str, int] = Field(default_factory=dict)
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
