from typing import Annotated
from fastapi import APIRouter, Depends, Response
from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.core.config import get_settings
from app.models import Role
from app.repositories.authorization_drafts import AuthorizationRepository
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.rag import RAGAnalysisRepository
from app.schemas.prior_auth import DraftHistoryResponse, DraftUpdate, PriorAuthorizationDraftResponse
from app.services.audit import record_audit
from app.services.azure_openai import get_azure_openai_service
from app.services.prior_auth_draft import PriorAuthorizationDraftService
from app.services.prompt_manager import PromptLoader
router = APIRouter(prefix="/prior-auth", tags=["prior authorization drafts"])
def get_draft_service() -> PriorAuthorizationDraftService:
    return PriorAuthorizationDraftService(AuthorizationRepository(), ClinicalAnalysisRepository(), RAGAnalysisRepository(), PromptLoader(get_settings().prompts_dir), get_azure_openai_service())
DraftService = Annotated[PriorAuthorizationDraftService, Depends(get_draft_service)]
@router.post("/generate/{document_id}", response_model=PriorAuthorizationDraftResponse, dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER))])
def generate(document_id: int, db: DbSession, service: DraftService, current_user: CurrentUser):
    value = service.generate(db, document_id, current_user.id); record_audit(db, user_id=current_user.id, action="generate_prior_auth_draft", resource=f"documents/{document_id}"); db.commit(); return value
@router.get("/{document_id}", response_model=DraftHistoryResponse, dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER, Role.REVIEWER))])
def get_draft(document_id: int, db: DbSession, service: DraftService):
    return {"latest": service.latest(db, document_id), "history": service.drafts.history(db, document_id)}
@router.put("/{document_id}", response_model=PriorAuthorizationDraftResponse, dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER))])
def save_draft(document_id: int, payload: DraftUpdate, db: DbSession, service: DraftService, current_user: CurrentUser):
    value = service.save(db, document_id, payload.draft_json, current_user.id); record_audit(db, user_id=current_user.id, action="edit_prior_auth_draft", resource=f"documents/{document_id}"); db.commit(); return value
@router.delete("/{document_id}", status_code=204, dependencies=[Depends(require_roles(Role.ADMIN))])
def delete_draft(document_id: int, db: DbSession, service: DraftService, current_user: CurrentUser): service.delete(db, document_id); record_audit(db, user_id=current_user.id, action="delete_prior_auth_draft", resource=f"documents/{document_id}"); db.commit()
@router.get("/{document_id}/export/pdf", dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER, Role.REVIEWER))])
def export_pdf(document_id: int, db: DbSession, service: DraftService): return Response(service.pdf(service.latest(db, document_id)), media_type="application/pdf", headers={"Content-Disposition": f"attachment; filename=prior-auth-{document_id}.pdf"})
