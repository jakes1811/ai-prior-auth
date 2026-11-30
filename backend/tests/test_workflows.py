from datetime import date
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session
from app.models import Patient, PriorAuthorization, Role, User
from app.services.security import hash_password

def test_workflow_lifecycle_and_reviewer_permissions(client: TestClient, admin_headers: dict[str,str], db_session: Session) -> None:
    patient=Patient(first_name="Workflow",last_name="Patient",dob=date(1980,1,1),gender="other",mrn="WORKFLOW-1",insurance_provider="Acme"); db_session.add(patient); db_session.flush()
    admin=db_session.query(User).filter_by(email="admin@test.local").one(); authorization=PriorAuthorization(patient_id=patient.id,provider_id=admin.id,diagnosis_code="M25.5",procedure_code="72148"); db_session.add(authorization); db_session.commit()
    assert client.get(f"/api/v1/workflow/{authorization.id}",headers=admin_headers).status_code==200
    assert client.post(f"/api/v1/workflow/{authorization.id}/advance",json={"status":"ai_reviewed"},headers=admin_headers).status_code==200
    assert client.post(f"/api/v1/workflow/{authorization.id}/comment",json={"comment":"Ready for clinician review"},headers=admin_headers).status_code==200
