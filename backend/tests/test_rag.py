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
    mock_vectorstore.similarity_search.assert_called_once_with(query="theft punishment", k=8, filter=None)


@patch("app.rag.retriever.get_vectorstore")
def test_preserve_best_chunk_and_filter(mock_store):
    search = mock_store.return_value.similarity_search
    search.return_value = [
        Document(page_content=text, metadata={"document_id": key})
        for text, key in [("best", "a"), ("other", "a"), ("second", "b"), ("third", "c")]
    ]
    docs = retrieve("query", filters={"code": "BNS"}, top_k=2)
    assert [doc.page_content for doc in docs] == ["best", "second"]
    assert search.call_args.kwargs["filter"] == {"code": "BNS"}


def test_real_statute_manifest():
    from app.rag.seed import load_sections

    rows = load_sections()
    from collections import Counter
    assert len({r["metadata"]["document_id"] for r in rows}) == len(rows)
    assert Counter(r["metadata"]["code"] for r in rows) == {
        "BNS": 27, "BNSS": 15, "BSA": 13, "IPC": 24, "CRPC": 15, "IEA": 14,
        "ARNESH": 1, "LALITA": 1, "ARJUN": 1, "COI": 7, "CHAIN": 1,
        "TELECOM": 1, "MADRAS": 1, "BIHAR": 1, "HONOUR": 1, "NDPS": 1, "DPA": 1,
    }
    for row in rows:
        meta = row["metadata"]
        assert 1 <= meta["page_start"] <= meta["page_end"]
        assert meta["source"].startswith("https://")
        assert row["text"].strip()
        if meta["document_type"] == "Judgment":
            assert meta["court"] == "Supreme Court of India"
            assert meta["decision_date"] in meta["citation"]
            assert meta["source"].startswith("https://api.sci.gov.in/")
        elif meta["code"] == "COI":
            assert "Article " + meta["section"] in meta["citation"]
            if meta["document_id"] == "in-coi-a19":
                assert "assemble peaceably" in row["text"] and "(6) Nothing" in row["text"]
        elif meta["code"] in ("BIHAR", "TELECOM"):
            assert "rule " + meta["section"] in meta["citation"]
            assert row["text"].replace("4-A.", "4A.").startswith(meta["section"] + ".")
        else:
            n = meta["section"]
            assert row["text"].lstrip("[").startswith((n + ". ", f"Section {n} -"))
            assert meta["citation"] == f"{meta['case_name']}, section {n}"
            assert "STATE AMENDMENT" not in row["text"]

@pytest.mark.parametrize("text,code,number", [
    ("Section 65B of the Indian Evidence Act", "IEA", "65B"),
    ("Cr.P.C. 154", "CRPC", "154"),
    ("IPC Section 420", "IPC", "420"),
    ("Bharatiya Nyaya Sanhita, 2023", "BNS", None),
    ("BNSS 482", "BNSS", "482"),
    ("BSA 63", "BSA", "63"),
])
def test_explicit_references(text, code, number):
    from app.rag.legislation import references
    assert references(text) == ({code}, {(code, number)} if number else set())


def test_scope_preserves_filters_and_excludes_conflicting_reference():
    from app.rag.legislation import scope
    where, pins = scope("section 302 of IPC", ["BNS"], {"jurisdiction": "India"})
    assert pins == set()
    assert where == {"$and": [{"jurisdiction": "India"}, {"$or": [
        {"code": {"$in": ["BNS"]}}, {"document_type": "Judgment"}]}]}
    assert scope("theft in 2023", [], None) == (None, set())


@patch("app.rag.retriever.get_vectorstore")
def test_exact_section_outside_dense_candidates(mock_store):
    store = mock_store.return_value
    store.similarity_search.return_value = [Document(page_content="other")]
    store.get.return_value = {"documents": ["original passage"], "metadatas": [
        {"document_id": "x", "code": "IPC", "section": "420"}]}
    result = retrieve("section 420", applicable_laws=["IPC"], top_k=1)
    assert result[0].page_content == "original passage"
    assert store.get.call_args.kwargs["where"] == store.similarity_search.call_args.kwargs["filter"]


@patch("app.rag.retriever.get_vectorstore")
def test_keyword_recovery_without_dense_candidates(mock_store):
    store = mock_store.return_value
    store.similarity_search.return_value = []
    store.get.return_value = {"documents": ["irrelevant", "specific term"],
                              "metadatas": [{"document_id": "1"}, {"document_id": "2"}]}
    assert [d.page_content for d in retrieve("specific")] == ["specific term"]


@patch("app.rag.retriever.get_vectorstore")
def test_judgment_context_keeps_separate_passage_ids(mock_store):
    store = mock_store.return_value
    store.similarity_search.return_value = []
    meta = [{"document_id": doc, "document_type": "Judgment",
             "chunk_index": index, "chunk_id": f"{doc}:chunk:{index}"}
            for doc, index in [("a", 0), ("a", 1), ("a", 2), ("a", 5), ("b", 0)]]
    store.get.return_value = {
        "documents": ["direction", "notice", "sanctions", "remote", "other"],
        "metadatas": meta,
    }
    assert len(retrieve("sanctions", top_k=1)) == 1
    result = retrieve("sanctions", top_k=1, judgment_context=True)
    assert [d.metadata for d in result] == [meta[2], meta[0], meta[1]]
