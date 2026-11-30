from sqlalchemy import func, select
from sqlalchemy.orm import Session
from app.models import PriorAuthorizationDraft
from app.repositories.base import Repository
class AuthorizationRepository(Repository[PriorAuthorizationDraft]):
    def __init__(self) -> None: super().__init__(PriorAuthorizationDraft)
    def latest(self, db: Session, document_id: int) -> PriorAuthorizationDraft | None: return db.scalar(select(PriorAuthorizationDraft).where(PriorAuthorizationDraft.document_id == document_id).order_by(PriorAuthorizationDraft.version.desc()))
    def history(self, db: Session, document_id: int) -> list[PriorAuthorizationDraft]: return list(db.scalars(select(PriorAuthorizationDraft).where(PriorAuthorizationDraft.document_id == document_id).order_by(PriorAuthorizationDraft.version.desc())))
    def next_version(self, db: Session, document_id: int) -> int: return (db.scalar(select(func.max(PriorAuthorizationDraft.version)).where(PriorAuthorizationDraft.document_id == document_id)) or 0) + 1
