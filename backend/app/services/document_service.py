from datetime import datetime, timezone

from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.models import Document, DocumentStatus
from app.repositories.documents import DocumentRepository
from app.services.document_extraction import DocumentExtractionService
from app.services.document_storage import DocumentStorageService
from app.services.ocr import OCRService


class DocumentService:
    def __init__(self, repository: DocumentRepository, storage: DocumentStorageService, extraction: DocumentExtractionService) -> None:
        self.repository = repository
        self.storage = storage
        self.extraction = extraction

    async def upload(self, db: Session, *, patient_id: int, uploaded_by: int, file: UploadFile) -> Document:
        original_filename, stored_name, storage_path, size = await self.storage.save_upload(file)
        try:
            document = self.repository.create(db, {
                "patient_id": patient_id,
                "uploaded_by": uploaded_by,
                "filename": stored_name,
                "original_filename": original_filename,
                "file_type": original_filename.rsplit(".", 1)[-1].lower(),
                "mime_type": self.storage.validate_upload(original_filename, None)[1],
                "size": size,
                "storage_path": storage_path,
                "status": DocumentStatus.PROCESSING,
            })
            db.commit()
        except Exception:
            db.rollback()
            self.storage.delete(storage_path)
            raise
        return self.extract(db, document.id)

    def get(self, db: Session, document_id: int) -> Document:
        document = self.repository.get_with_relationships(db, document_id)
        if not document:
            raise NotFoundError("Document not found")
        return document

    def extract(self, db: Session, document_id: int) -> Document:
        document = self.get(db, document_id)
        document.status = DocumentStatus.PROCESSING
        document.extraction_error = None
        try:
            result = self.extraction.extract(self.storage.resolve_relative_path(document.storage_path), document.mime_type)
            if document.text_path:
                self.storage.delete(document.text_path)
            document.text_path = self.storage.write_text(document.id, result.text)
            document.page_count = result.page_count
            document.word_count = result.word_count
            document.extraction_confidence = result.confidence
            document.extracted_at = datetime.now(timezone.utc)
            document.status = DocumentStatus.EXTRACTED
        except Exception as exc:
            document.status = DocumentStatus.FAILED
            document.extraction_error = str(exc)[:2000]
        db.commit()
        return self.get(db, document_id)

    def get_text(self, db: Session, document_id: int) -> tuple[Document, str]:
        document = self.get(db, document_id)
        if document.status != DocumentStatus.EXTRACTED or not document.text_path:
            raise AppError(409, "Document text has not been extracted")
        return document, self.storage.read_text(document.text_path)

    def delete(self, db: Session, document_id: int) -> Document:
        document = self.get(db, document_id)
        storage_path, text_path = document.storage_path, document.text_path
        db.delete(document)
        db.commit()
        self.storage.delete(storage_path)
        self.storage.delete(text_path)
        return document


def get_document_service() -> DocumentService:
    settings = get_settings()
    storage = DocumentStorageService(settings.storage_dir, settings.max_upload_size_bytes)
    return DocumentService(DocumentRepository(), storage, DocumentExtractionService(OCRService()))
