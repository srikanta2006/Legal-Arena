import pytest
from unittest.mock import patch, MagicMock
from app.graph.state import DebateState
from app.models.schemas import JudgeOutput, JudgeScores, AgentScores
from app.agents.judge import judge_node

pytestmark = pytest.mark.usefixtures("simulated_review")

@pytest.fixture
def mock_state():
    return DebateState(
        case_facts="The defendant was found with the stolen diamond.",
        legal_question="Is the defendant guilty of theft under IPC 378?",
        round_number=1,
        max_rounds=1,
        prosecution_argument="The defendant's possession implies guilt.",
        prosecution_sources=[],
        prosecution_memory=[],
        defence_argument="The defendant bought the diamond innocently.",
        defence_sources=[],
        defence_memory=[],
        judge_observations="",
        judge_scores=None,
        debate_history=[],
        final_verdict=None,
        decisive_factor=None
    )

@patch("app.agents.judge.get_llm")
def test_judge_node(mock_get_llm, mock_state):
    # Mock LLM and structured output
    mock_llm = MagicMock()
    mock_structured_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    mock_get_llm.return_value = mock_llm
    
    # The chain is created as prompt | structured_llm
    with patch("app.agents.judge.ChatPromptTemplate") as mock_prompt:
        mock_chain = MagicMock()
        mock_analysis = JudgeOutput(
            scores=JudgeScores(
                prosecution=AgentScores(legal_validity=8, logical_coherence=7, precedent_support=9),
                defence=AgentScores(legal_validity=6, logical_coherence=8, precedent_support=5)
            ),
            observations="Prosecution had stronger precedent.",
            questions=["What about section X?"],
            clarifications=["Explain point Y."]
        )
        mock_chain.invoke.return_value = mock_analysis
        
        mock_prompt_instance = MagicMock()
        mock_prompt_instance.__or__.return_value = mock_chain
        mock_prompt.from_messages.return_value = mock_prompt_instance
        
        # Execute node
        result = judge_node(mock_state)
        
        assert "judge_scores" in result
        assert result["judge_scores"].prosecution.legal_validity == 8
        assert result["judge_observations"] == "Prosecution had stronger precedent."
        assert result["judge_questions"] == ["What about section X?"]
        assert result["required_clarifications"] == ["Explain point Y."]
        assert "final_verdict" not in result

@patch("app.agents.judge.get_llm")
def test_final_verdict_node(mock_get_llm, mock_state):
    from app.models.schemas import FinalVerdictOutput
    from app.agents.judge import final_verdict_node

    mock_llm = MagicMock()
    mock_structured_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    mock_get_llm.return_value = mock_llm
    
    with patch("app.agents.judge.ChatPromptTemplate") as mock_prompt:
        mock_chain = MagicMock()
        from app.models.schemas import PublicRound
        score = AgentScores(legal_validity=5, logical_coherence=5, precedent_support=0)
        mock_state["debate_history"] = [PublicRound(
            round_number=1, prosecution_argument=mock_state["prosecution_argument"],
            defence_argument=mock_state["defence_argument"], prosecution_sources=[], defence_sources=[],
            evaluation=JudgeOutput(scores=JudgeScores(prosecution=score, defence=score), observations="Disputed."))]
        mock_analysis = FinalVerdictOutput(
            round_impacts=[dict(round_number=1, impact="Possession disputed.")], decisive_round=1,
            verdict="Guilty",
            legal_reasoning="The prosecution established intent.",
            strongest_prosecution="Direct evidence of presence.",
            strongest_defence="Lack of direct witness.",
            key_authorities=[],
            decisive_issue="Possession of the diamond.",
            what_turned_the_case="Inability to explain possession."
        )
        mock_chain.invoke.return_value = mock_analysis
        
        mock_prompt_instance = MagicMock()
        mock_prompt_instance.__or__.return_value = mock_chain
        mock_prompt.from_messages.return_value = mock_prompt_instance
        
        # Execute node
        result = final_verdict_node(mock_state)
        
        assert "final_verdict_details" in result
        assert result["final_verdict_details"].verdict == "Guilty"
        assert result["final_verdict_details"].decisive_issue == "Possession of the diamond."
