from typing import Any

from sqlalchemy import Select, or_, select
from sqlalchemy.orm import Session

from app.core.exceptions import ConflictError, NotFoundError
from app.models import Appeal, Document, Patient, Policy, PriorAuthorization
from app.repositories.base import Repository


class ResourceService:
    def __init__(self, model: type[Any]) -> None:
        self.repository: Repository[Any] = Repository(model)

    def get(self, db: Session, entity_id: int) -> Any:
        entity = self.repository.get(db, entity_id)
        if not entity:
            raise NotFoundError()
        return entity

    def create(self, db: Session, values: dict[str, Any]) -> Any:
        return self.repository.create(db, values)

    def update(self, db: Session, entity_id: int, values: dict[str, Any]) -> Any:
        entity = self.get(db, entity_id)
        return self.repository.update(db, entity, values)

    def delete(self, db: Session, entity_id: int) -> None:
        self.repository.delete(db, self.get(db, entity_id))

    def list(self, db: Session, *, offset: int, limit: int, statement: Select[Any] | None = None) -> tuple[list[Any], int]:
        return self.repository.list(db, offset=offset, limit=limit, statement=statement)


patients = ResourceService(Patient)
documents = ResourceService(Document)
policies = ResourceService(Policy)
prior_authorizations = ResourceService(PriorAuthorization)
appeals = ResourceService(Appeal)


def patient_search(search: str | None, insurance_provider: str | None) -> Select[tuple[Patient]]:
    statement = select(Patient).order_by(Patient.last_name, Patient.first_name)
    if search:
        value = f"%{search}%"
        statement = statement.where(or_(Patient.first_name.ilike(value), Patient.last_name.ilike(value), Patient.mrn.ilike(value)))
    if insurance_provider:
        statement = statement.where(Patient.insurance_provider.ilike(f"%{insurance_provider}%"))
    return statement


def policy_search(search: str | None, payer: str | None, category: str | None) -> Select[tuple[Policy]]:
    statement = select(Policy).order_by(Policy.created_at.desc())
    if search:
        statement = statement.where(or_(Policy.title.ilike(f"%{search}%"), Policy.source.ilike(f"%{search}%")))
    if payer:
        statement = statement.where(Policy.payer.ilike(f"%{payer}%"))
    if category:
        statement = statement.where(Policy.category.ilike(f"%{category}%"))
    return statement
