from sqlalchemy import select
from sqlalchemy.orm import Session
from app.models import AuthorizationWorkflow, NotificationEvent, WorkflowComment, WorkflowEvent
from app.repositories.base import Repository

class WorkflowRepository(Repository[AuthorizationWorkflow]):
    def __init__(self) -> None: super().__init__(AuthorizationWorkflow)
    def by_authorization(self, db: Session, authorization_id: int): return db.scalar(select(AuthorizationWorkflow).where(AuthorizationWorkflow.authorization_id == authorization_id))
    def queue(self, db: Session, statuses: list[str]): return list(db.scalars(select(AuthorizationWorkflow).where(AuthorizationWorkflow.current_status.in_(statuses)).order_by(AuthorizationWorkflow.updated_at.desc())))
class WorkflowHistoryRepository:
    def events(self, db: Session, workflow_id: int): return list(db.scalars(select(WorkflowEvent).where(WorkflowEvent.workflow_id == workflow_id).order_by(WorkflowEvent.timestamp.desc())))
    def comments(self, db: Session, workflow_id: int): return list(db.scalars(select(WorkflowComment).where(WorkflowComment.workflow_id == workflow_id).order_by(WorkflowComment.created_at.desc())))
class NotificationRepository(Repository[NotificationEvent]):
    def __init__(self) -> None: super().__init__(NotificationEvent)
