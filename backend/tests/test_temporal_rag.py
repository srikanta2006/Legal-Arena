from datetime import date
from unittest.mock import patch

import pytest

from app.rag.legislation import references
from app.rag.retriever import retrieve
from app.rag.seed import check_fragment, load_sections
from app.rag.temporal import eligible


def test_ordinary_places_do_not_restrict_retrieval():
    assert references("The complainant moved from Madras to Bihar.") == (set(), set())


def test_quotation_boundary():
    rows = [r for r in load_sections() if r["metadata"].get("quotation_only")]
    assert len(rows) == 2
    for row in rows:
        check_fragment(row)
        with pytest.raises(ValueError, match="Unreviewed"):
            check_fragment(dict(row, text=row["text"] + " additional content"))


def test_constitution_dates_and_aliases():
    assert references("Constitution Article 21") == ({"COI"}, {("COI", "21")})
    assert references("Article 19 of the Constitution of India") == ({"COI"}, {("COI", "19")})
    versions = [r for r in load_sections() if r["metadata"]["document_id"].startswith("in-coi-a19")]
    for year, expected in [(1950, "-original"), (1958, "-1951"), (1991, "-1963"), (2019, "")]:
        rows = [r for r in versions if eligible(r["metadata"], date(year, 5, 1))]
        assert [r["metadata"]["document_id"] for r in rows] == ["in-coi-a19" + expected]
        assert ("sovereignty" in rows[0]["text"]) == (year >= 1964)


def test_unverified_editions_and_exact_dates():
    statute = {"document_id": "a", "year": 1980}
    day = date(2000, 1, 20)
    assert eligible(statute, day)
    assert not eligible(statute, day, strict=True)
    assert not eligible({"document_id": "a"}, day)
    judgment = {"document_type": "Judgment", "decision_date": "2000-01-21"}
    assert not eligible(judgment, day)
    assert eligible(judgment, date(2000, 1, 21), strict=True)
    assert not eligible({"document_id": "in-iea-s65B", "year": 1872}, day)


@patch("app.rag.retriever.get_vectorstore")
def test_date_filter_runs_before_both_searches(mock):
    store = mock.return_value
    store.get.side_effect = [
        {"metadatas": [{"document_id": "a", "year": 1990}, {"document_id": "b", "year": 2023}]},
        {"documents": [], "metadatas": []},
    ]
    store.similarity_search.return_value = []
    retrieve("notice", as_of=date(2000, 1, 1))
    where = store.similarity_search.call_args.kwargs["filter"]
    assert where == {"document_id": {"$in": ["a"]}}
    assert store.get.call_args.kwargs["where"] == where


@patch("app.rag.retriever.get_vectorstore")
def test_no_eligible_records_does_not_fall_back(mock):
    mock.return_value.get.return_value = {"metadatas": [{"document_id": "x", "year": 2024}]}
    assert retrieve("notice", as_of=date(2001, 1, 1)) == []
    mock.return_value.similarity_search.assert_not_called()
    with pytest.raises(ValueError):
        retrieve("notice", strict_dates=True)


@patch("app.rag.retriever.get_vectorstore")
def test_distant_subsections_keep_citable_chunks(mock):
    store = mock.return_value
    store.similarity_search.return_value = []
    store.get.return_value = {
        "documents": ["unrelated material", "(3) notice", "(7) restriction"],
        "metadatas": [dict(document_id="a", code="IPC", section="42", chunk_id=str(i))
                      for i in range(3)],
    }
    docs = retrieve("material", applicable_laws=["IPC 42(3)", "IPC 42(7)"],
                    top_k=1, clause_context=True)
    assert {d.metadata["chunk_id"] for d in docs} == {"1", "2"}


@patch("app.rag.retriever.get_vectorstore")
def test_hint_cannot_replace_lead_or_inject_unranked_section(mock):
    store = mock.return_value
    store.similarity_search.return_value = []
    store.get.return_value = {
        "documents": ["theft theft", "theft", "unrelated"],
        "metadatas": [dict(document_id=str(i), code="IPC", section=str(i), chunk_id=str(i))
                      for i in (378, 379, 420)],
    }
    docs = retrieve("theft", applicable_laws=["IPC 379", "IPC 420"])
    assert [d.metadata["section"] for d in docs] == ["378", "379"]
    direct = retrieve("IPC 420", applicable_laws=["IPC 379"])
    assert direct[0].metadata["section"] == "420"


@patch("app.rag.retriever.get_vectorstore")
def test_deeper_search_preserves_scope_and_lead(mock):
    from langchain_core.documents import Document

    def section(number):
        return Document(page_content="sample", metadata={
            "document_id": str(number), "chunk_id": str(number),
            "code": "IPC", "section": str(number)})

    lead, other, hint = map(section, (378, 379, 420))
    store = mock.return_value
    store.similarity_search.side_effect = [[lead, other], [other, hint, lead]]
    store.get.return_value = {"documents": [], "metadatas": []}
    result = retrieve("property", applicable_laws=["IPC 420"], top_k=2,
                      filters={"jurisdiction": "India"})
    assert result == [lead, hint]
    first, second = store.similarity_search.call_args_list
    assert first.kwargs["filter"] == second.kwargs["filter"]
    assert (first.kwargs["k"], second.kwargs["k"]) == (8, 40)
