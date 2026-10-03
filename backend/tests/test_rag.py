import pytest
from unittest.mock import patch, MagicMock
from app.rag.ingest import ingest_documents
from app.rag.retriever import retrieve
from langchain_core.documents import Document

@pytest.fixture
def sample_dataset():
    return [
        {
            "text": "Any person who commits theft shall be punished with imprisonment of either description for a term which may extend to three years, or with fine, or with both. This is IPC Section 378.",
            "metadata": {
                "document_id": "ipc_378",
                "case_name": "Indian Penal Code",
                "citation": "IPC Sec 378",
                "document_type": "Statute"
            }
        },
        {
            "text": "The Supreme Court in State vs. John held that mere possession of stolen goods is sufficient to presume guilt under IPC Section 378 if unexplained.",
            "metadata": {
                "document_id": "sc_case_123",
                "case_name": "State vs. John",
                "citation": "2026 SC 123",
                "document_type": "Judgment"
            }
        }
    ]

@patch("app.rag.ingest.get_vectorstore")
def test_ingest_documents(mock_get_vectorstore, sample_dataset):
    mock_vectorstore = MagicMock()
    mock_get_vectorstore.return_value = mock_vectorstore
    
    num_chunks = ingest_documents(sample_dataset)
    
    assert num_chunks == 2
    mock_vectorstore.add_documents.assert_called_once()
    args, kwargs = mock_vectorstore.add_documents.call_args
    assert len(args[0]) == 2
    assert args[0][0].metadata["document_id"] == "ipc_378"

@patch("app.rag.retriever.get_vectorstore")
def test_retrieve(mock_get_vectorstore):
    mock_vectorstore = MagicMock()
    mock_get_vectorstore.return_value = mock_vectorstore
    
    mock_vectorstore.similarity_search.return_value = [
        Document(page_content="Any person who commits theft...", metadata={"document_id": "ipc_378", "citation": "IPC Sec 378"}),
        Document(page_content="The Supreme Court in State vs. John...", metadata={"document_id": "sc_case_123", "citation": "2026 SC 123"})
    ]
    
    results = retrieve("theft punishment", top_k=2)
    
    assert len(results) == 2
    assert results[0].metadata["citation"] == "IPC Sec 378"
    mock_vectorstore.similarity_search.assert_called_once_with(query="theft punishment", k=2, filter=None)
