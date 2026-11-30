from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import ApprovalPrediction
from app.repositories.base import Repository


class ApprovalPredictionRepository(Repository[ApprovalPrediction]):
    def __init__(self) -> None:
        super().__init__(ApprovalPrediction)

    def latest(self, db: Session, document_id: int) -> ApprovalPrediction | None:
        return db.scalar(select(ApprovalPrediction).where(ApprovalPrediction.document_id == document_id).order_by(ApprovalPrediction.created_at.desc(), ApprovalPrediction.id.desc()))
