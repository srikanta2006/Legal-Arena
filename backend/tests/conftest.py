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
def isolate_request_windows(monkeypatch, tmp_path):
    from app.config import settings
    monkeypatch.setattr(settings, "OBSERVABILITY_DB", str(tmp_path / "events.sqlite3"))
    monkeypatch.setattr(settings, "OBSERVABILITY_OPERATOR_TOKEN", None)
    monkeypatch.setattr(settings, "OBSERVABILITY_DASHBOARD_ENABLED", False)
    from app.services import limits
    monkeypatch.setattr(limits, "_windows", {})
