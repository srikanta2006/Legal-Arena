from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_create_case():
    case_data = {
        "title": "State vs. John Doe",
        "facts": "John Doe was found at the scene with the stolen item.",
        "legal_question": "Did John Doe commit theft?",
        "jurisdiction": "India",
        "applicable_laws": ["IPC Section 378"]
    }
    
    response = client.post("/api/cases", json=case_data)
    assert response.status_code == 200
    data = response.json()
    assert data["title"] == case_data["title"]
    assert data["facts"] == case_data["facts"]
    assert "case_id" in data
    assert "created_at" in data

    client.headers["X-Case-Token"] = response.headers["X-Case-Token"]
    case_id = data["case_id"]
    response = client.get(f"/api/cases/{case_id}")
    assert response.status_code == 200
    get_data = response.json()
    assert get_data["case_id"] == case_id

def test_get_nonexistent_case():
    response = client.get("/api/cases/nonexistent-id")
    assert response.status_code == 404
