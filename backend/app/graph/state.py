from typing import TypedDict, Annotated, List, Optional
import operator
from app.models.schemas import Source, JudgeScores, StrategyMemory, FinalVerdictOutput

class DebateState(TypedDict):
    case_facts: str
    legal_question: str
    round_number: int
    max_rounds: int

    prosecution_argument: str
    prosecution_sources: List[Source]
    prosecution_memory: Optional[StrategyMemory]

    defence_argument: str
    defence_sources: List[Source]
    defence_memory: Optional[StrategyMemory]

    judge_observations: str
    judge_scores: Optional[JudgeScores]
    judge_questions: List[str]
    required_clarifications: List[str]
    
    debate_history: Annotated[List[str], operator.add]
    final_verdict_details: Optional[FinalVerdictOutput]
