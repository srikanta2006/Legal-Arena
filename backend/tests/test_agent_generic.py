import pytest
from unittest.mock import MagicMock, patch
from app.models.schemas import Case, LegalAnalysis, Source
from app.agents.generic import analyze_case

@pytest.fixture
def mock_case():
    return Case(
        title="State vs. Test Defendant",
        facts="Defendant found with stolen goods.",
        legal_question="Is the defendant guilty of theft?",
        jurisdiction="India",
        applicable_laws=["IPC 378"],
        case_id="test_123",
        created_at="2026-10-03T10:00:00Z"
    )

@patch("app.agents.generic.get_llm")
def test_analyze_case(mock_get_llm, mock_case):
    # Setup mock LLM and its structured output
    mock_llm = MagicMock()
    mock_structured_llm = MagicMock()
    mock_llm.with_structured_output.return_value = mock_structured_llm
    mock_get_llm.return_value = mock_llm
    
    # Mock the chain invocation result
    mock_analysis = LegalAnalysis(
        legal_issues=["Theft under IPC 378", "Possession of stolen goods"],
        argument="The defendant was found in possession, which implies theft.",
        authorities=[
            Source(
                document_id="doc1",
                case_name="State vs. X",
                citation="2026 SC 12",
                relevant_text="Possession presumes guilt unless explained."
            )
        ],
        statutory_provisions=["IPC 378"],
        assumptions=["Goods were not planted."],
        weaknesses=["Possession could be innocent."]
    )
    
    # The chain is created as prompt | structured_llm
    # To mock this, we mock the resulting chain's invoke method
    with patch("app.agents.generic.ChatPromptTemplate") as mock_prompt:
        mock_chain = MagicMock()
        mock_chain.invoke.return_value = mock_analysis
        
        # When prompt | structured_llm is called, return mock_chain
        mock_prompt_instance = MagicMock()
        mock_prompt_instance.__or__.return_value = mock_chain
        mock_prompt.from_messages.return_value = mock_prompt_instance
        
        # Run the function
        result = analyze_case(mock_case)
        
        assert isinstance(result, LegalAnalysis)
        assert len(result.legal_issues) == 2
        assert result.statutory_provisions[0] == "IPC 378"
        assert len(result.authorities) == 1
        assert result.authorities[0].document_id == "doc1"
