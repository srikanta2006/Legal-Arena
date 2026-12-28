from typing import TypedDict, Annotated, List, Optional
import operator
from app.models.issues import Submission
from app.models.schemas import Source, JudgeScores, FinalVerdictOutput, PublicRound

class DebateInput(TypedDict):
    case_facts: str
    legal_question: str
    applicable_laws: List[str]
    round_number: int
    max_rounds: int


class DebateState(DebateInput):
    prosecution_irac: Optional[Submission]
    defence_irac: Optional[Submission]
    prosecution_argument: str
    prosecution_sources: List[Source]

    defence_argument: str
    defence_sources: List[Source]

    judge_observations: str
    judge_scores: Optional[JudgeScores]
    judge_questions: List[str]
    required_clarifications: List[str]
    
    debate_history: Annotated[List[PublicRound], operator.add]
    final_verdict_details: Optional[FinalVerdictOutput]
