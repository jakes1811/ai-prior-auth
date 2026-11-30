from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Role, User
from app.services.security import hash_password


def test_patient_crud_and_search(client: TestClient, admin_headers: dict[str, str]) -> None:
    payload = {"first_name": "Alex", "last_name": "Smith", "dob": "1980-01-01", "gender": "other", "mrn": "MRN-1", "insurance_provider": "Acme Health"}
    created = client.post("/api/v1/patients", headers=admin_headers, json=payload)
    assert created.status_code == 201
    patient_id = created.json()["id"]
    listed = client.get("/api/v1/patients?search=Smith&limit=10", headers=admin_headers)
    assert listed.status_code == 200 and listed.json()["total"] == 1
    updated = client.patch(f"/api/v1/patients/{patient_id}", headers=admin_headers, json={"insurance_provider": "Northstar"})
    assert updated.json()["insurance_provider"] == "Northstar"
    assert client.delete(f"/api/v1/patients/{patient_id}", headers=admin_headers).status_code == 204


def test_reviewer_cannot_create_patient(client: TestClient, db_session: Session) -> None:
    db_session.add(User(full_name="Reviewer", email="reviewer@test.local", password_hash=hash_password("StrongPass123!"), role=Role.REVIEWER))
    db_session.commit()
    login = client.post("/api/v1/auth/login", data={"username": "reviewer@test.local", "password": "StrongPass123!"})
    headers = {"Authorization": f"Bearer {login.json()['access_token']}"}
    response = client.post("/api/v1/patients", headers=headers, json={"first_name": "Alex", "last_name": "Smith", "dob": "1980-01-01", "gender": "other", "mrn": "MRN-2", "insurance_provider": "Acme"})
    assert response.status_code == 403
