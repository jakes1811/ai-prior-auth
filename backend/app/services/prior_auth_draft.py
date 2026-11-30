import json
import logging
from io import BytesIO
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas
from sqlalchemy.orm import Session
from pydantic import ValidationError
from app.core.exceptions import AppError, NotFoundError
from app.models import Document
from app.repositories.authorization_drafts import AuthorizationRepository
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.rag import RAGAnalysisRepository
from app.schemas.prior_auth import PriorAuthorizationDraftContent
from app.services.azure_openai import AzureOpenAIService
from app.services.prompt_manager import PromptLoader

logger = logging.getLogger(__name__)

class PriorAuthorizationDraftService:
    def __init__(self, drafts: AuthorizationRepository, clinical: ClinicalAnalysisRepository, rag: RAGAnalysisRepository, prompts: PromptLoader, gpt: AzureOpenAIService) -> None: self.drafts, self.clinical, self.rag, self.prompts, self.gpt = drafts, clinical, rag, prompts, gpt
    def _messages(self, clinical: dict[str, object], rag: dict[str, object]) -> tuple[str, str]:
        system = self.prompts.load("system.md"); template = self.prompts.load("prior_auth_drafting.md"); coding = self.prompts.load("coding_guidelines.md")
        return system + "\n\n" + coding, template.replace("{{clinical_analysis}}", json.dumps(clinical)).replace("{{rag_analysis}}", json.dumps(rag))
    def generate(self, db: Session, document_id: int, user_id: int):
        document = db.get(Document, document_id)
        if not document: raise NotFoundError("Document not found")
        clinical = self.clinical.get_by_document_id(db, document_id); rag = self.rag.get_by_document_id(db, document_id)
        if not clinical or not rag: raise AppError(409, "Clinical analysis and policy interpretation are required before drafting")
        system, prompt = self._messages(clinical.summary_json, rag.response_json)
        raw_content = self.gpt.generate_json(system, prompt)
        try:
            content = PriorAuthorizationDraftContent.model_validate(raw_content)
        except ValidationError as exc:
            logger.error(
                "Prior authorization draft validation failed for document_id=%s; raw_gpt_json=%s; errors=%s",
                document_id,
                json.dumps(raw_content, ensure_ascii=False, default=str),
                exc.errors(),
            )
            raise AppError(502, "Prior authorization draft returned an invalid structured result") from exc
        draft = self.drafts.create(db, {"patient_id": document.patient_id, "document_id": document_id, "analysis_id": clinical.id, "rag_analysis_id": rag.id, "draft_json": content.model_dump(), "version": self.drafts.next_version(db, document_id), "created_by": user_id})
        db.commit(); db.refresh(draft); return draft
    def latest(self, db: Session, document_id: int):
        draft = self.drafts.latest(db, document_id)
        if not draft: raise NotFoundError("Prior authorization draft not found")
        return draft
    def save(self, db: Session, document_id: int, content: PriorAuthorizationDraftContent, user_id: int):
        current = self.latest(db, document_id)
        draft = self.drafts.create(db, {"patient_id": current.patient_id, "document_id": document_id, "analysis_id": current.analysis_id, "rag_analysis_id": current.rag_analysis_id, "draft_json": content.model_dump(), "version": self.drafts.next_version(db, document_id), "created_by": user_id})
        db.commit(); db.refresh(draft); return draft
    def delete(self, db: Session, document_id: int) -> None:
        for draft in self.drafts.history(db, document_id): db.delete(draft)
        db.commit()
    def pdf(self, draft) -> bytes:
        buffer = BytesIO(); document = canvas.Canvas(buffer, pagesize=letter); y = 750
        document.setFont("Helvetica-Bold", 16); document.drawString(54, y, "Prior Authorization Draft"); y -= 30
        for title, value in draft.draft_json.items():
            document.setFont("Helvetica-Bold", 10); document.drawString(54, y, title.replace("_", " ").title()); y -= 14
            document.setFont("Helvetica", 9); text = json.dumps(value) if isinstance(value, list) else str(value)
            for line in text[:1600].splitlines() or [text[:1600]]: document.drawString(62, y, line[:110]); y -= 12
            y -= 8
            if y < 70: document.showPage(); y = 750
        document.save(); return buffer.getvalue()
