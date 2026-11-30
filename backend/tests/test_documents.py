from io import BytesIO
from datetime import date
from pathlib import Path

import fitz
from docx import Document as DocxDocument
from fastapi.testclient import TestClient
from PIL import Image
from sqlalchemy.orm import Session

from app.api.v1.documents import get_document_service
from app.main import app
from app.models import Patient
from app.repositories.documents import DocumentRepository
from app.services.document_extraction import DocumentExtractionService
from app.services.document_service import DocumentService
from app.services.document_storage import DocumentStorageService


class StubOCR:
    def extract(self, path: Path) -> tuple[str, float]:
        return "OCR extracted content", 98.5


def make_service(tmp_path: Path) -> DocumentService:
    storage = DocumentStorageService(tmp_path, 20 * 1024 * 1024)
    return DocumentService(DocumentRepository(), storage, DocumentExtractionService(StubOCR()))


def create_patient(db_session: Session) -> Patient:
    patient = Patient(first_name="Document", last_name="Patient", dob=date(1980, 1, 1), gender="other", mrn="DOC-100", insurance_provider="Acme")
    db_session.add(patient); db_session.commit()
    return patient


def pdf_bytes() -> bytes:
    document = fitz.open(); page = document.new_page(); page.insert_text((72, 72), "PDF extracted content"); data = document.tobytes(); document.close(); return data


def docx_bytes() -> bytes:
    document = DocxDocument(); document.add_paragraph("DOCX extracted content"); output = BytesIO(); document.save(output); return output.getvalue()


def image_bytes() -> bytes:
    image = Image.new("RGB", (40, 40), color="white"); output = BytesIO(); image.save(output, format="PNG"); return output.getvalue()


def test_upload_extract_and_delete_pdf(client: TestClient, admin_headers: dict[str, str], db_session: Session, tmp_path: Path) -> None:
    service = make_service(tmp_path); app.dependency_overrides[get_document_service] = lambda: service
    patient = create_patient(db_session)
    response = client.post("/api/v1/documents/upload", headers=admin_headers, data={"patient_id": str(patient.id)}, files={"file": ("report.pdf", pdf_bytes(), "application/pdf")})
    assert response.status_code == 201
    body = response.json(); assert body["status"] == "extracted" and body["word_count"] > 0
    text = client.get(f"/api/v1/documents/{body['id']}/text", headers=admin_headers)
    assert "PDF extracted content" in text.json()["text"]
    assert client.delete(f"/api/v1/documents/{body['id']}", headers=admin_headers).status_code == 204


def test_docx_and_image_uploads(client: TestClient, admin_headers: dict[str, str], db_session: Session, tmp_path: Path) -> None:
    app.dependency_overrides[get_document_service] = lambda: make_service(tmp_path)
    patient = create_patient(db_session)
    for name, content, mime in [("notes.docx", docx_bytes(), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"), ("scan.png", image_bytes(), "image/png")]:
        response = client.post("/api/v1/documents/upload", headers=admin_headers, data={"patient_id": str(patient.id)}, files={"file": (name, content, mime)})
        assert response.status_code == 201 and response.json()["status"] == "extracted"


def test_rejects_invalid_and_oversized_uploads(client: TestClient, admin_headers: dict[str, str], db_session: Session, tmp_path: Path) -> None:
    app.dependency_overrides[get_document_service] = lambda: make_service(tmp_path)
    patient = create_patient(db_session)
    invalid = client.post("/api/v1/documents/upload", headers=admin_headers, data={"patient_id": str(patient.id)}, files={"file": ("malware.exe", b"MZ", "application/octet-stream")})
    assert invalid.status_code == 415
    oversized = client.post("/api/v1/documents/upload", headers=admin_headers, data={"patient_id": str(patient.id)}, files={"file": ("large.pdf", b"%PDF-" + b"x" * (20 * 1024 * 1024), "application/pdf")})
    assert oversized.status_code == 413
