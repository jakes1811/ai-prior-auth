from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse

from app.api.dependencies import CurrentUser, DbSession, PageParams, require_roles
from app.models import Document, Role
from app.schemas.common import Page
from app.schemas.documents import DocumentResponse, DocumentTextResponse
from app.services.audit import record_audit
from app.services.document_service import DocumentService, get_document_service
from app.services.resources import patients

router = APIRouter(prefix="/documents", tags=["documents"])
DocumentServiceDependency = Annotated[DocumentService, Depends(get_document_service)]
read_roles = [Depends(require_roles(Role.ADMIN, Role.PROVIDER, Role.REVIEWER))]
write_roles = [Depends(require_roles(Role.ADMIN, Role.PROVIDER))]


def _ensure_manage_permission(document: Document, current_user: CurrentUser) -> None:
    if current_user.role == Role.PROVIDER and document.uploaded_by != current_user.id:
        raise HTTPException(status_code=403, detail="Providers can only manage their own documents")


@router.post("/upload", response_model=DocumentResponse, status_code=status.HTTP_201_CREATED, dependencies=write_roles)
async def upload_document(
    db: DbSession,
    service: DocumentServiceDependency,
    current_user: CurrentUser,
    patient_id: Annotated[int, Form(gt=0)],
    file: Annotated[UploadFile, File(description="PDF, DOCX, PNG, JPG, or JPEG up to 20 MB")],
) -> Document:
    patients.get(db, patient_id)
    document = await service.upload(db, patient_id=patient_id, uploaded_by=current_user.id, file=file)
    record_audit(db, user_id=current_user.id, action="upload", resource=f"documents/{document.id}")
    db.commit()
    return document


@router.get("", response_model=Page[DocumentResponse], dependencies=read_roles)
def list_documents(
    db: DbSession,
    service: DocumentServiceDependency,
    page: PageParams,
    patient_id: int | None = None,
    filename: str | None = None,
    uploaded_from: datetime | None = None,
    uploaded_to: datetime | None = None,
) -> Page[DocumentResponse]:
    offset, limit = page
    items, total = service.repository.list(db, offset=offset, limit=limit, statement=service.repository.search(patient_id=patient_id, filename=filename, uploaded_from=uploaded_from, uploaded_to=uploaded_to))
    return Page(items=items, total=total, offset=offset, limit=limit)


@router.get("/{document_id}/text", response_model=DocumentTextResponse, dependencies=read_roles)
def get_document_text(document_id: int, db: DbSession, service: DocumentServiceDependency) -> DocumentTextResponse:
    document, text = service.get_text(db, document_id)
    return DocumentTextResponse(document_id=document.id, text=text, page_count=document.page_count, word_count=document.word_count, extracted_at=document.extracted_at, confidence=document.extraction_confidence)


@router.get("/{document_id}/content", dependencies=read_roles)
def get_document_content(document_id: int, db: DbSession, service: DocumentServiceDependency) -> FileResponse:
    document = service.get(db, document_id)
    path = service.storage.resolve_relative_path(document.storage_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Stored document is unavailable")
    return FileResponse(path, media_type=document.mime_type, filename=document.original_filename, content_disposition_type="inline")


@router.get("/{document_id}", response_model=DocumentResponse, dependencies=read_roles)
def get_document(document_id: int, db: DbSession, service: DocumentServiceDependency) -> Document:
    return service.get(db, document_id)


@router.post("/{document_id}/extract", response_model=DocumentResponse, dependencies=write_roles)
def extract_document(document_id: int, db: DbSession, service: DocumentServiceDependency, current_user: CurrentUser) -> Document:
    _ensure_manage_permission(service.get(db, document_id), current_user)
    document = service.extract(db, document_id)
    record_audit(db, user_id=current_user.id, action="extract", resource=f"documents/{document.id}")
    db.commit()
    return document


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=write_roles)
def delete_document(document_id: int, db: DbSession, service: DocumentServiceDependency, current_user: CurrentUser) -> None:
    _ensure_manage_permission(service.get(db, document_id), current_user)
    service.delete(db, document_id)
    record_audit(db, user_id=current_user.id, action="delete", resource=f"documents/{document_id}")
    db.commit()
