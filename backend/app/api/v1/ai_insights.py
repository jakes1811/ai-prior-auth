from typing import Annotated

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.core.config import get_settings
from app.models import Role
from app.repositories.approval_predictions import ApprovalPredictionRepository
from app.repositories.authorization_drafts import AuthorizationRepository
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.rag import RAGAnalysisRepository
from app.schemas.ai_insights import ApprovalPredictionResponse
from app.services.ai_insights import AIInsightService
from app.services.audit import record_audit
from app.services.azure_openai import get_azure_openai_service
from app.services.prompt_manager import PromptLoader

router = APIRouter(prefix="/ai", tags=["AI intelligence"])


def get_ai_insight_service() -> AIInsightService:
    return AIInsightService(ApprovalPredictionRepository(), AuthorizationRepository(), ClinicalAnalysisRepository(), RAGAnalysisRepository(), PromptLoader(get_settings().prompts_dir), get_azure_openai_service())


InsightService = Annotated[AIInsightService, Depends(get_ai_insight_service)]


@router.post("/predict/{document_id}", response_model=ApprovalPredictionResponse, dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER))])
def predict(document_id: int, db: DbSession, service: InsightService, current_user: CurrentUser, regenerate: bool = Query(default=False)) -> ApprovalPredictionResponse:
    result = service.generate(db, document_id, current_user.id, regenerate)
    record_audit(db, user_id=current_user.id, action="generate_ai_insight", resource=f"documents/{document_id}")
    db.commit()
    return result


@router.get("/prediction/{document_id}", response_model=ApprovalPredictionResponse, dependencies=[Depends(require_roles(Role.ADMIN, Role.PROVIDER, Role.REVIEWER))])
def prediction(document_id: int, db: DbSession, service: InsightService) -> ApprovalPredictionResponse:
    return service.get(db, document_id)


@router.delete("/prediction/{document_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_roles(Role.ADMIN))])
def delete_prediction(document_id: int, db: DbSession, service: InsightService, current_user: CurrentUser) -> None:
    service.delete(db, document_id)
    record_audit(db, user_id=current_user.id, action="delete_ai_insight", resource=f"documents/{document_id}")
    db.commit()
