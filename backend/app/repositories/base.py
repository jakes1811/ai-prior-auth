from typing import Any, Generic, TypeVar

from sqlalchemy import Select, func, select
from sqlalchemy.orm import Session

from app.db.base import Base

ModelType = TypeVar("ModelType", bound=Base)


class Repository(Generic[ModelType]):
    def __init__(self, model: type[ModelType]) -> None:
        self.model = model

    def get(self, db: Session, entity_id: int) -> ModelType | None:
        return db.get(self.model, entity_id)

    def list(self, db: Session, *, offset: int = 0, limit: int = 20, statement: Select[tuple[ModelType]] | None = None) -> tuple[list[ModelType], int]:
        query = statement if statement is not None else select(self.model)
        total = db.scalar(select(func.count()).select_from(query.subquery())) or 0
        items = list(db.scalars(query.offset(offset).limit(limit)))
        return items, total

    def create(self, db: Session, values: dict[str, Any]) -> ModelType:
        entity = self.model(**values)
        db.add(entity)
        db.flush()
        db.refresh(entity)
        return entity

    def update(self, db: Session, entity: ModelType, values: dict[str, Any]) -> ModelType:
        for key, value in values.items():
            setattr(entity, key, value)
        db.flush()
        db.refresh(entity)
        return entity

    def delete(self, db: Session, entity: ModelType) -> None:
        db.delete(entity)
        db.flush()
