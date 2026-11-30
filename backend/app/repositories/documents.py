from datetime import datetime

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import Document
from app.repositories.base import Repository


class DocumentRepository(Repository[Document]):
    def __init__(self) -> None:
        super().__init__(Document)

    def get_with_relationships(self, db: Session, document_id: int) -> Document | None:
        statement = select(Document).options(joinedload(Document.patient), joinedload(Document.uploader)).where(Document.id == document_id)
        return db.scalar(statement)

    def search(self, *, patient_id: int | None, filename: str | None, uploaded_from: datetime | None, uploaded_to: datetime | None) -> Select[tuple[Document]]:
        statement = select(Document).options(joinedload(Document.patient), joinedload(Document.uploader)).order_by(Document.uploaded_at.desc())
        if patient_id:
            statement = statement.where(Document.patient_id == patient_id)
        if filename:
            statement = statement.where(or_(Document.filename.ilike(f"%{filename}%"), Document.original_filename.ilike(f"%{filename}%")))
        if uploaded_from:
            statement = statement.where(Document.uploaded_at >= uploaded_from)
        if uploaded_to:
            statement = statement.where(Document.uploaded_at <= uploaded_to)
        return statement
