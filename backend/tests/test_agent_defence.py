import pytest
from unittest.mock import patch, MagicMock
from app.graph.state import DebateState
from app.models.schemas import AgentOutput, StrategyMemory
from app.agents.defence import defence_node

pytestmark = pytest.mark.usefixtures("simulated_review")

@pytest.fixture
def mock_state():
    return DebateState(
        case_facts="The defendant was found with the stolen diamond.",
        legal_question="Is the defendant guilty of theft under IPC 378?",
        round_number=1,
        prosecution_argument="The defendant's possession implies guilt.",
        prosecution_sources=[],
        prosecution_memory=[],
        defence_argument="",
        defence_sources=[],
        defence_memory=[],
        judge_observations="",
        judge_scores=None,
        debate_history=[],
        final_verdict=None,
        decisive_factor=None
    )

@patch("app.agents.defence.retrieve")
@patch("app.agents.defence.get_llm")
def test_defence_node(mock_get_llm, mock_retrieve, mock_state):
    # Mock RAG retrieval
    mock_retrieve.return_value = []
    
    # Mock LLM and structured output
    mock_llm = MagicMock()
    mock_structured_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    mock_get_llm.return_value = mock_llm
    
    # The chain is created as prompt | structured_llm
    with patch("app.agents.defence.ChatPromptTemplate") as mock_prompt:
        mock_chain = MagicMock()
        mock_analysis = AgentOutput(
            argument="The defendant bought the diamond innocently.",
            sources=[],
            memory=StrategyMemory(previous_arguments=["Argued innocent purchase."])
        )
        mock_chain.invoke.return_value = mock_analysis
        
        mock_prompt_instance = MagicMock()
        mock_prompt_instance.__or__.return_value = mock_chain
        mock_prompt.from_messages.return_value = mock_prompt_instance
        
        # Execute node
        result = defence_node(mock_state)
        
        assert "defence_argument" in result
        assert result["defence_argument"].startswith("The defendant bought the diamond innocently.")
        assert len(result["defence_memory"].previous_arguments) == 1
        
        # Verify RAG was called
        mock_retrieve.assert_called_once()
        assert "No supporting authority" in result["defence_argument"]
