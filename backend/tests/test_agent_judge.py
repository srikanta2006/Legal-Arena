import pytest
from unittest.mock import patch, MagicMock
from app.graph.state import DebateState
from app.models.schemas import JudgeOutput, JudgeScores, AgentScores
from app.agents.judge import judge_node

@pytest.fixture
def mock_state():
    return DebateState(
        case_facts="The defendant was found with the stolen diamond.",
        legal_question="Is the defendant guilty of theft under IPC 378?",
        round_number=3,
        max_rounds=3,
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
            clarifications=["Explain point Y."],
            final_verdict="Guilty",
            decisive_factor="Lack of evidence for innocent purchase."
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
        assert result["final_verdict"] == "Guilty"
        assert result["decisive_factor"] == "Lack of evidence for innocent purchase."
