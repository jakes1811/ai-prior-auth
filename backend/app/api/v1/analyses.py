from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.models import Document, Role
from app.schemas.clinical_analyses import ClinicalAnalysisResponse
from app.services.audit import record_audit
from app.services.clinical_analysis import ClinicalAnalysisService, get_clinical_analysis_service

router = APIRouter(prefix="/analysis", tags=["clinical analysis"])
ClinicalAnalysisDependency = Annotated[ClinicalAnalysisService, Depends(get_clinical_analysis_service)]
read_roles = [Depends(require_roles(Role.ADMIN, Role.PROVIDER, Role.REVIEWER))]
write_roles = [Depends(require_roles(Role.ADMIN, Role.PROVIDER))]


def _ensure_document_access(db: Session, document_id: int, current_user: CurrentUser, *, manage: bool) -> None:
    document = db.get(Document, document_id)
    if not document:
        raise HTTPException(status_code=404, detail="Document not found")
    if manage and current_user.role == Role.PROVIDER and document.uploaded_by != current_user.id:
        raise HTTPException(status_code=403, detail="Providers can only analyze their own documents")


@router.post("/{document_id}", response_model=ClinicalAnalysisResponse, dependencies=write_roles)
def analyze_document(document_id: int, db: DbSession, service: ClinicalAnalysisDependency, current_user: CurrentUser) -> ClinicalAnalysisResponse:
    _ensure_document_access(db, document_id, current_user, manage=True)
    analysis = service.analyze(db, document_id)
    record_audit(db, user_id=current_user.id, action="clinical_analysis", resource=f"documents/{document_id}")
    db.commit()
    return analysis


@router.get("/{document_id}", response_model=ClinicalAnalysisResponse, dependencies=read_roles)
def get_analysis(document_id: int, db: DbSession, service: ClinicalAnalysisDependency, current_user: CurrentUser) -> ClinicalAnalysisResponse:
    _ensure_document_access(db, document_id, current_user, manage=current_user.role == Role.PROVIDER)
    return service.get(db, document_id)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=write_roles)
def delete_analysis(document_id: int, db: DbSession, service: ClinicalAnalysisDependency, current_user: CurrentUser) -> None:
    _ensure_document_access(db, document_id, current_user, manage=True)
    service.delete(db, document_id)
    record_audit(db, user_id=current_user.id, action="delete_clinical_analysis", resource=f"documents/{document_id}")
    db.commit()
