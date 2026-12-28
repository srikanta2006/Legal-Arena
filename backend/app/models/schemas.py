from app.models.issues import ElementFinding, IssueRecord
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import datetime

class HealthResponse(BaseModel):
    status: str = "ok"

class CaseCreate(BaseModel):
    title: str = Field(..., description="Title of the case")
    facts: str = Field(..., description="Facts of the case")
    legal_question: str = Field(..., description="The main legal question to resolve")
    jurisdiction: str = Field(..., description="Jurisdiction of the case (e.g. India)")
    applicable_laws: List[str] = Field(..., description="List of applicable laws or acts")

class Case(CaseCreate):
    case_id: str
    created_at: datetime

class Source(BaseModel):
    document_id: str
    case_name: str
    citation: str
    relevant_text: str
    metadata: dict[str, str | int] = Field(default_factory=dict)

class AgentScores(BaseModel):
    legal_validity: int = Field(..., ge=0, le=10)
    logical_coherence: int = Field(..., ge=0, le=10)
    precedent_support: int = Field(..., ge=0, le=10)

class JudgeScores(BaseModel):
    prosecution: AgentScores
    defence: AgentScores

class LegalAnalysis(BaseModel):
    legal_issues: List[str] = Field(..., description="Key legal issues identified")
    argument: str = Field(..., description="Constructed legal argument")
    authorities: List[Source] = Field(..., description="Cited authorities supporting the argument")
    statutory_provisions: List[str] = Field(..., description="Statutory provisions relevant to the case")
    assumptions: List[str] = Field(..., description="Assumptions made in the analysis")
    weaknesses: List[str] = Field(..., description="Identified weaknesses in the argument")

class StrategyMemory(BaseModel):
    previous_arguments: List[str] = Field(default_factory=list, description="Summary of previously made arguments")
    cited_authorities: List[str] = Field(default_factory=list, description="Leave empty. The server records citations.")
    concessions: List[str] = Field(default_factory=list, description="Points conceded to the opponent")
    weaknesses_identified: List[str] = Field(default_factory=list, description="Weaknesses identified in opponent's case")
    unresolved_issues: List[str] = Field(default_factory=list, description="Issues that still need to be addressed")
    successful_arguments: List[str] = Field(default_factory=list, description="Arguments that were successful")

class AgentOutput(BaseModel):
    argument: str = Field(..., description="The constructed legal argument for this round")
    sources: List[str] = Field(description="Exact retrieved chunk IDs relied on, or an empty list")
    memory: StrategyMemory = Field(..., description="Strategy memory to retain for the next round")

class JudgeOutput(BaseModel):
    scores: JudgeScores = Field(..., description="Scores assigned to prosecution and defence")
    observations: str = Field(..., description="Observations explaining the scoring")
    questions: List[str] = Field(default_factory=list, description="Questions for the agents to address in the next round")
    clarifications: List[str] = Field(default_factory=list, description="Clarifications requested by the judge")

class PublicRound(BaseModel, extra="forbid", frozen=True):
    issue_record: IssueRecord | None = None
    round_number: int = Field(ge=1)
    prosecution_argument: str
    defence_argument: str
    prosecution_sources: list[Source]
    defence_sources: list[Source]
    evaluation: JudgeOutput


class RoundImpact(BaseModel, extra="forbid"):
    round_number: int = Field(ge=1)
    impact: str = Field(min_length=1, description="Brief public finding on how this round affected the outcome")


class FinalVerdictOutput(BaseModel):
    round_impacts: list[RoundImpact] = Field(description="One public finding per round, in order")
    decisive_round: int = Field(ge=1, description="Round containing the decisive development or issue")
    verdict: str = Field(..., description="The final verdict")
    legal_reasoning: str = Field(..., description="Legal reasoning summary")
    strongest_prosecution: str = Field(..., description="Strongest prosecution argument")
    strongest_defence: str = Field(..., description="Strongest defence argument")
    key_authorities: List[str] = Field(default_factory=list, description="Exact supplied chunk IDs relied upon, or an empty list")
    decisive_issue: str = Field(..., description="The decisive issue")
    what_turned_the_case: str = Field(..., description="What turned the case summary")

class ReviewedVerdict(FinalVerdictOutput):
    elements: list[ElementFinding]


class AnalysisDraft(BaseModel):
    legal_issues: list[str]
    argument: str
    authorities: list[str] = Field(description="Exact retrieved chunk IDs relied on")
    assumptions: list[str]
    weaknesses: list[str]
