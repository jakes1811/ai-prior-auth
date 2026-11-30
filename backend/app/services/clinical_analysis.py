import logging
from time import perf_counter

from sqlalchemy.orm import Session
from pydantic import ValidationError

from app.core.config import get_settings
from app.core.exceptions import AppError, NotFoundError
from app.models import ClinicalAnalysis, DocumentStatus
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.documents import DocumentRepository
from app.schemas.clinical_analyses import ClinicalAnalysisResult
from app.services.azure_openai import AzureOpenAIService, get_azure_openai_service
from app.services.document_storage import DocumentStorageService
from app.services.prompt_manager import PromptLoader, PromptManager

logger = logging.getLogger(__name__)


class ClinicalAnalysisService:
    def __init__(self, repository: ClinicalAnalysisRepository, documents: DocumentRepository, storage: DocumentStorageService, prompts: PromptManager, azure: AzureOpenAIService) -> None:
        self.repository = repository
        self.documents = documents
        self.storage = storage
        self.prompts = prompts
        self.azure = azure

    def analyze(self, db: Session, document_id: int) -> ClinicalAnalysis:
        document = self.documents.get(db, document_id)
        if not document:
            raise NotFoundError("Document not found")
        if document.status != DocumentStatus.EXTRACTED or not document.text_path:
            raise AppError(409, "Document text must be extracted before clinical analysis")
        clinical_text = self.storage.read_text(document.text_path)
        if not clinical_text.strip():
            raise AppError(422, "Document contains no extracted text to analyze")
        logger.info("Starting clinical analysis for document_id=%s, text_length=%s", document_id, len(clinical_text))
        system_prompt, user_prompt = self.prompts.clinical_analysis_messages(clinical_text)
        started_at = perf_counter()
        try:
            result = ClinicalAnalysisResult.model_validate(self.azure.generate_json(system_prompt, user_prompt))
        except ValidationError as exc:
            logger.exception("Clinical analysis validation failed")
            print("=" * 80)
            print("VALIDATION ERRORS")
            print(exc.errors())
            print("=" * 80)
            raise AppError(502, "Clinical analysis returned an invalid structured result") from exc
        processing_time = perf_counter() - started_at
        existing = self.repository.get_by_document_id(db, document_id)
        values = {"summary_json": result.model_dump(), "model": self.azure.deployment, "processing_time": processing_time}
        if existing:
            analysis = self.repository.update(db, existing, values)
        else:
            analysis = self.repository.create(db, {"document_id": document_id, **values})
        db.commit()
        db.refresh(analysis)
        logger.info("Clinical analysis completed for document_id=%s", document_id)
        return analysis

    def get(self, db: Session, document_id: int) -> ClinicalAnalysis:
        analysis = self.repository.get_by_document_id(db, document_id)
        if not analysis:
            raise NotFoundError("Clinical analysis not found")
        return analysis

    def delete(self, db: Session, document_id: int) -> None:
        analysis = self.get(db, document_id)
        self.repository.delete(db, analysis)
        db.commit()


def get_clinical_analysis_service() -> ClinicalAnalysisService:
    settings = get_settings()
    storage = DocumentStorageService(settings.storage_dir, settings.max_upload_size_bytes)
    prompts = PromptManager(PromptLoader(settings.prompts_dir))
    return ClinicalAnalysisService(ClinicalAnalysisRepository(), DocumentRepository(), storage, prompts, get_azure_openai_service())
