from typing import Annotated
from fastapi import APIRouter, Depends
from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.core.config import get_settings
from app.models import Role
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.rag import RAGAnalysisRepository
from app.schemas.rag import RAGAnalysisResponse
from app.services.audit import record_audit
from app.services.azure_openai import get_azure_openai_service
from app.repositories.rag import PolicyChunkRepository
from app.services.prompt_manager import PromptLoader
from app.services.prompt_service import PolicyPromptService
from app.services.rag_service import RAGService

router = APIRouter(prefix="/rag", tags=["policy interpretation"])
def get_rag_service() -> RAGService:
    settings = get_settings()
    return RAGService(ClinicalAnalysisRepository(), RAGAnalysisRepository(), PolicyChunkRepository(), PolicyPromptService(PromptLoader(settings.prompts_dir)), get_azure_openai_service())
RAGDependency = Annotated[RAGService, Depends(get_rag_service)]

@router.post("/analyze/{document_id}", response_model=RAGAnalysisResponse, dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER))])
def analyze(document_id: int, db: DbSession, service: RAGDependency, current_user: CurrentUser) -> RAGAnalysisResponse:
    result = service.analyze(db, document_id); record_audit(db, user_id=current_user.id, action="policy_interpretation", resource=f"documents/{document_id}"); db.commit(); return result

@router.get("/result/{document_id}", response_model=RAGAnalysisResponse, dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER, Role.REVIEWER))])
def result(document_id: int, db: DbSession, service: RAGDependency) -> RAGAnalysisResponse:
    value = service.results.get_by_document_id(db, document_id)
    if not value: from app.core.exceptions import NotFoundError; raise NotFoundError("Policy interpretation not found")
    return value
