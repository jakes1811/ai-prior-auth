from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ClinicalAnalysis
from app.repositories.base import Repository


class ClinicalAnalysisRepository(Repository[ClinicalAnalysis]):
    def __init__(self) -> None:
        super().__init__(ClinicalAnalysis)

    def get_by_document_id(self, db: Session, document_id: int) -> ClinicalAnalysis | None:
        return db.scalar(select(ClinicalAnalysis).where(ClinicalAnalysis.document_id == document_id))
