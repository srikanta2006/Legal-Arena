import pytest

from app.rag import claims


@pytest.fixture
def simulated_review(monkeypatch):
    """Keep pre-existing graph tests offline. Real enforcement has a separate suite."""
    def review(statements, allowed, case_record=None):
        links = [claims.Support(chunk_id=k, excerpt=s.relevant_text) for k, s in allowed.items()]
        return claims.Review(factual_record_consistent=True, findings=[
            claims.Finding(statement_id=i, status="supported" if links else "nonlegal", support=links)
            for i in range(1, len(statements) + 1)
        ])

    monkeypatch.setattr(claims, "_review", review)


@pytest.fixture(autouse=True)
def isolate_request_windows(monkeypatch):
    from app.services import limits
    monkeypatch.setattr(limits, "_windows", {})
