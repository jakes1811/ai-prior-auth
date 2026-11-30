from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.v1.analyses import get_clinical_analysis_service
from app.main import app
from app.models import Document, DocumentStatus, Patient
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.documents import DocumentRepository
from app.services.clinical_analysis import ClinicalAnalysisService
from app.services.document_storage import DocumentStorageService
from app.services.prompt_manager import PromptLoader, PromptManager


class MockAzureOpenAI:
    deployment = "gpt-4o-test"

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, object]:
        assert "Never invent" in system_prompt
        assert "Chest pain" in user_prompt
        return {
            "patient_summary": "Patient reports chest pain.", "chief_complaint": "Chest pain",
            "diagnoses": ["Chest pain"], "symptoms": ["Chest pain"], "medications": [], "procedures": [],
            "allergies": [], "lab_results": [], "imaging": [], "treatment_history": [],
            "medical_necessity": None, "missing_documentation": [], "confidence": 0.91,
        }


def analysis_service(tmp_path: Path) -> ClinicalAnalysisService:
    storage = DocumentStorageService(tmp_path, 20 * 1024 * 1024)
    prompt_dir = Path(__file__).parents[1] / "prompts"
    return ClinicalAnalysisService(ClinicalAnalysisRepository(), DocumentRepository(), storage, PromptManager(PromptLoader(prompt_dir)), MockAzureOpenAI())  # type: ignore[arg-type]


def extracted_document(db: Session, storage: DocumentStorageService) -> Document:
    patient = Patient(first_name="Clinical", last_name="Patient", dob=date(1980, 1, 1), gender="other", mrn="ANALYSIS-100", insurance_provider="Acme")
    db.add(patient); db.flush()
    source_path = storage.uploads_dir / "source.txt"; source_path.write_text("source", encoding="utf-8")
    document = Document(patient_id=patient.id, filename="source.pdf", original_filename="source.pdf", file_type="pdf", mime_type="application/pdf", size=6, storage_path="uploads/source.txt", status=DocumentStatus.EXTRACTED)
    db.add(document); db.flush()
    document.text_path = storage.write_text(document.id, "Chief complaint: Chest pain.")
    db.commit()
    return document


def test_analysis_api_lifecycle(client: TestClient, admin_headers: dict[str, str], db_session: Session, tmp_path: Path) -> None:
    service = analysis_service(tmp_path)
    app.dependency_overrides[get_clinical_analysis_service] = lambda: service
    document = extracted_document(db_session, service.storage)
    created = client.post(f"/api/v1/analysis/{document.id}", headers=admin_headers)
    assert created.status_code == 200
    assert created.json()["summary_json"]["chief_complaint"] == "Chest pain"
    fetched = client.get(f"/api/v1/analysis/{document.id}", headers=admin_headers)
    assert fetched.status_code == 200 and fetched.json()["model"] == "gpt-4o-test"
    assert client.delete(f"/api/v1/analysis/{document.id}", headers=admin_headers).status_code == 204


def test_analysis_requires_extracted_text(client: TestClient, admin_headers: dict[str, str], db_session: Session, tmp_path: Path) -> None:
    service = analysis_service(tmp_path)
    app.dependency_overrides[get_clinical_analysis_service] = lambda: service
    patient = Patient(first_name="Pending", last_name="Text", dob=date(1980, 1, 1), gender="other", mrn="ANALYSIS-101", insurance_provider="Acme")
    db_session.add(patient); db_session.flush()
    document = Document(patient_id=patient.id, filename="pending.pdf", original_filename="pending.pdf", file_type="pdf", mime_type="application/pdf", size=1, storage_path="uploads/pending.pdf", status=DocumentStatus.UPLOADED)
    db_session.add(document); db_session.commit()
    response = client.post(f"/api/v1/analysis/{document.id}", headers=admin_headers)
    assert response.status_code == 409
