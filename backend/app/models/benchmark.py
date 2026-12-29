"""Offline benchmark contracts. Only to_case() output belongs in a trial."""
from datetime import date
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, PositiveInt, StringConstraints

from app.models.schemas import CaseCreate

Text = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
CaseId = Annotated[str, Field(pattern=r"^LA-[0-9]{3}$")]
Authorities = Annotated[list[Text], Field(min_length=1)]


class BenchmarkInput(CaseCreate):
    model_config = ConfigDict(extra="forbid")
    case_id: CaseId
    title: Literal["Legal question"]
    facts: Text
    legal_question: Text
    jurisdiction: Literal["India"]
    applicable_laws: Authorities

    def to_case(self) -> CaseCreate:
        return CaseCreate(
            title=self.title,
            facts=self.facts,
            legal_question=self.legal_question,
            jurisdiction=self.jurisdiction,
            applicable_laws=self.applicable_laws,
        )


class Reference(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: CaseId
    split: Literal["development", "holdout"]
    category: Literal["procedure", "offences", "evidence", "constitutional", "bail"]
    difficulty: Literal["basic", "intermediate", "advanced"]
    expected_issue: Text
    answer: Literal["yes", "no"]
    actual_outcome: Text
    required_points: Annotated[list[Text], Field(min_length=2)]
    critical_error: Text
    relevant_authorities: Authorities
    target_document_id: Text


class JudgmentSource(BaseModel):
    model_config = ConfigDict(extra="forbid")
    case_id: CaseId
    document_id: Text
    case_name: Text
    citation: Text
    decision_date: date
    court: Literal["Supreme Court of India"]
    url: Annotated[str, Field(pattern=r"^https://api\.sci\.gov\.in/[A-Za-z0-9_./-]+\.pdf$")]
    path: Text
    sha256: Annotated[str, Field(pattern=r"^[0-9a-f]{64}$")]
    page_count: PositiveInt
    fact_pages: Annotated[list[PositiveInt], Field(min_length=1)]
    holding_pages: Annotated[list[PositiveInt], Field(min_length=1)]
