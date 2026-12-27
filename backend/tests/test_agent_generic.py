import pytest
from unittest.mock import MagicMock, patch
from app.models.schemas import Case, LegalAnalysis, AnalysisDraft
from app.rag.seed import load_sections
from app.rag.ingest import split_documents
from app.agents.generic import analyze_case

pytestmark = pytest.mark.usefixtures("simulated_review")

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
    doc = next(d for d in split_documents(load_sections()) if d.metadata["document_id"] == "in-ipc-s378")
    mock_analysis = AnalysisDraft(
        legal_issues=["Theft", "Possession of stolen goods"],
        argument="The defendant was found in possession, which implies theft.",
        authorities=[doc.metadata["chunk_id"]],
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
        with patch("app.agents.generic.retrieve", return_value=[doc]):
            result = analyze_case(mock_case)
        
        assert isinstance(result, LegalAnalysis)
        assert len(result.legal_issues) == 2
        assert result.statutory_provisions[0] == doc.metadata["citation"]
        assert len(result.authorities) == 1
        assert result.authorities[0].document_id == doc.metadata["document_id"]
