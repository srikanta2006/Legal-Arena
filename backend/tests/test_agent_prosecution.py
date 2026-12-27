import pytest
from unittest.mock import patch, MagicMock
from app.graph.state import DebateState
from app.models.schemas import AgentOutput, Source, StrategyMemory
from app.agents.prosecution import prosecution_node

pytestmark = pytest.mark.usefixtures("simulated_review")

@pytest.fixture
def mock_state():
    return DebateState(
        case_facts="The defendant was found with the stolen diamond.",
        legal_question="Is the defendant guilty of theft under IPC 378?",
        round_number=1,
        prosecution_argument="",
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

@patch("app.agents.prosecution.retrieve")
@patch("app.agents.prosecution.get_llm")
def test_prosecution_node(mock_get_llm, mock_retrieve, mock_state):
    # Mock RAG retrieval
    mock_retrieve.return_value = []
    
    # Mock LLM and structured output
    mock_llm = MagicMock()
    mock_structured_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    mock_get_llm.return_value = mock_llm
    
    # The chain is created as prompt | structured_llm
    # To mock this, we patch ChatPromptTemplate
    with patch("app.agents.prosecution.ChatPromptTemplate") as mock_prompt:
        mock_chain = MagicMock()
        mock_analysis = AgentOutput(
            argument="The defendant's possession implies guilt.",
            sources=[],
            memory=StrategyMemory(previous_arguments=["Argued possession."])
        )
        mock_chain.invoke.return_value = mock_analysis
        
        mock_prompt_instance = MagicMock()
        mock_prompt_instance.__or__.return_value = mock_chain
        mock_prompt.from_messages.return_value = mock_prompt_instance
        
        # Execute node
        result = prosecution_node(mock_state)
        
        assert "prosecution_argument" in result
        assert result["prosecution_argument"].startswith("The defendant's possession implies guilt.")
        assert len(result["prosecution_memory"].previous_arguments) == 1
        
        # Verify RAG was called
        mock_retrieve.assert_called_once()
        assert "No supporting authority" in result["prosecution_argument"]
