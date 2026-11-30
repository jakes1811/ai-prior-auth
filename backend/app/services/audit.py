from sqlalchemy.orm import Session

from app.models import AuditLog


def record_audit(db: Session, *, user_id: int | None, action: str, resource: str) -> None:
    db.add(AuditLog(user_id=user_id, action=action, resource=resource))
