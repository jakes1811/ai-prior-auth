import json
import logging

from sqlalchemy import select
from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.core.exceptions import AppError, NotFoundError
from app.models import ApprovalPrediction, Document, PriorAuthorization
from app.repositories.approval_predictions import ApprovalPredictionRepository
from app.repositories.authorization_drafts import AuthorizationRepository
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.rag import RAGAnalysisRepository
from app.schemas.ai_insights import AIInsightResult
from app.services.azure_openai import AzureOpenAIService
from app.services.prompt_manager import PromptLoader

logger = logging.getLogger(__name__)


class ApprovalPredictionService:
    def score_inputs(self, clinical: dict[str, object], rag: dict[str, object], draft: dict[str, object], history: list[str]) -> dict[str, str]:
        return {"clinical_analysis": json.dumps(clinical), "rag_analysis": json.dumps(rag), "prior_auth_draft": json.dumps(draft), "historical_authorization_status": json.dumps(history)}


class ClinicalRecommendationService:
    def prompt_context(self, inputs: dict[str, str]) -> str:
        return "\n\n".join(f"{key}:\n{value}" for key, value in inputs.items())


class MissingEvidenceService:
    def validate_traceability(self, result: AIInsightResult, policy_citations: list[dict[str, object]]) -> AIInsightResult:
        allowed = {(str(item.get("section", "")), int(item.get("page", 0))) for item in policy_citations}
        result.policy_citations = [citation for citation in result.policy_citations if (citation.section, citation.page) in allowed]
        return result


class AIInsightService:
    def __init__(self, predictions: ApprovalPredictionRepository, drafts: AuthorizationRepository, clinical: ClinicalAnalysisRepository, rag: RAGAnalysisRepository, prompts: PromptLoader, azure: AzureOpenAIService) -> None:
        self.predictions, self.drafts, self.clinical, self.rag, self.prompts, self.azure = predictions, drafts, clinical, rag, prompts, azure
        self.scoring, self.recommendations, self.evidence = ApprovalPredictionService(), ClinicalRecommendationService(), MissingEvidenceService()

    def generate(self, db: Session, document_id: int, user_id: int, regenerate: bool = False) -> ApprovalPrediction:
        cached = self.predictions.latest(db, document_id)
        if cached and not regenerate:
            return cached
        document = db.get(Document, document_id)
        if not document:
            raise NotFoundError("Document not found")
        clinical, rag, draft = self.clinical.get_by_document_id(db, document_id), self.rag.get_by_document_id(db, document_id), self.drafts.latest(db, document_id)
        if not clinical or not rag or not draft:
            raise AppError(409, "Clinical analysis, policy interpretation, and prior authorization draft are required")
        history = [item.status.value for item in db.scalars(select(PriorAuthorization).where(PriorAuthorization.patient_id == document.patient_id).order_by(PriorAuthorization.updated_at.desc()).limit(10))]
        inputs = self.scoring.score_inputs(clinical.summary_json, rag.response_json, draft.draft_json, history)
        system = self.prompts.load("system.md")
        templates = [self.prompts.load(name) for name in ("approval_prediction.md", "clinical_recommendations.md", "missing_evidence.md")]
        template = "\n\n".join(templates)
        if any(f"{{{{{key}}}}}" not in template for key in inputs):
            raise AppError(500, "AI insight prompt template is invalid")
        prompt = template
        for key, value in inputs.items():
            prompt = prompt.replace(f"{{{{{key}}}}}", value)
        raw_content = self.azure.generate_json(system, self.recommendations.prompt_context({"instructions": prompt}))
        try:
            result = AIInsightResult.model_validate(raw_content)
        except ValidationError as exc:
            logger.error(
                "AI insight validation failed for document_id=%s; raw_gpt_json=%s; errors=%s",
                document_id,
                json.dumps(raw_content, ensure_ascii=False, default=str),
                exc.errors(),
            )
            raise AppError(502, "AI insight returned an invalid structured result") from exc
        result = self.evidence.validate_traceability(result, rag.response_json.get("policy_citations", []))
        prediction = self.predictions.create(db, {"patient_id": document.patient_id, "document_id": document_id, "draft_id": draft.id, "prediction_json": result.model_dump(), "approval_probability": result.approval_probability, "confidence": result.confidence, "risk_level": result.risk_level, "created_by": user_id})
        db.commit(); db.refresh(prediction)
        return prediction

    def get(self, db: Session, document_id: int) -> ApprovalPrediction:
        prediction = self.predictions.latest(db, document_id)
        if not prediction:
            raise NotFoundError("AI insight prediction not found")
        return prediction

    def delete(self, db: Session, document_id: int) -> None:
        prediction = self.get(db, document_id)
        self.predictions.delete(db, prediction)
        db.commit()
