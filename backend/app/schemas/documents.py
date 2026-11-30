from datetime import datetime

from pydantic import Field

from app.models import DocumentStatus
from app.schemas.common import ORMModel


class DocumentPatient(ORMModel):
    id: int
    first_name: str
    last_name: str
    mrn: str


class DocumentUploader(ORMModel):
    id: int
    full_name: str


class DocumentResponse(ORMModel):
    id: int
    patient_id: int
    filename: str
    original_filename: str
    mime_type: str
    size: int
    storage_path: str
    text_path: str | None
    status: DocumentStatus
    uploaded_by: int | None
    uploaded_at: datetime
    extracted_at: datetime | None
    page_count: int | None
    word_count: int | None
    extraction_confidence: float | None
    extraction_error: str | None
    patient: DocumentPatient
    uploader: DocumentUploader | None


class DocumentTextResponse(ORMModel):
    document_id: int
    text: str
    page_count: int | None
    word_count: int | None
    extracted_at: datetime | None
    confidence: float | None
