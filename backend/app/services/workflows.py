import logging

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session
from app.core.exceptions import AppError, NotFoundError
from app.models import AuthorizationStatus, NotificationEvent, PriorAuthorization, Role, WorkflowComment, WorkflowEvent, WorkflowStatus
from app.repositories.workflows import NotificationRepository, WorkflowHistoryRepository, WorkflowRepository

logger = logging.getLogger(__name__)

ALLOWED: dict[WorkflowStatus, set[WorkflowStatus]] = {
    WorkflowStatus.UPLOADED:{WorkflowStatus.EXTRACTED,WorkflowStatus.CANCELLED}, WorkflowStatus.EXTRACTED:{WorkflowStatus.CLINICAL_ANALYZED,WorkflowStatus.CANCELLED}, WorkflowStatus.CLINICAL_ANALYZED:{WorkflowStatus.POLICY_ANALYZED,WorkflowStatus.CANCELLED}, WorkflowStatus.POLICY_ANALYZED:{WorkflowStatus.DRAFT_GENERATED,WorkflowStatus.CANCELLED}, WorkflowStatus.DRAFT_GENERATED:{WorkflowStatus.AI_REVIEWED,WorkflowStatus.UNDER_CLINICIAN_REVIEW,WorkflowStatus.READY_FOR_SUBMISSION,WorkflowStatus.SUBMITTED,WorkflowStatus.CANCELLED}, WorkflowStatus.AI_REVIEWED:{WorkflowStatus.UNDER_CLINICIAN_REVIEW,WorkflowStatus.READY_FOR_SUBMISSION,WorkflowStatus.SUBMITTED,WorkflowStatus.CANCELLED}, WorkflowStatus.UNDER_CLINICIAN_REVIEW:{WorkflowStatus.READY_FOR_SUBMISSION,WorkflowStatus.SUBMITTED,WorkflowStatus.CANCELLED}, WorkflowStatus.READY_FOR_SUBMISSION:{WorkflowStatus.SUBMITTED,WorkflowStatus.CANCELLED}, WorkflowStatus.SUBMITTED:{WorkflowStatus.UNDER_PAYER_REVIEW,WorkflowStatus.APPROVED,WorkflowStatus.DENIED}, WorkflowStatus.UNDER_PAYER_REVIEW:{WorkflowStatus.APPROVED,WorkflowStatus.DENIED}, WorkflowStatus.DENIED:{WorkflowStatus.APPEAL_IN_PROGRESS}, WorkflowStatus.APPEAL_IN_PROGRESS:{WorkflowStatus.APPEAL_APPROVED,WorkflowStatus.APPEAL_DENIED}, WorkflowStatus.APPROVED:set(), WorkflowStatus.APPEAL_APPROVED:set(), WorkflowStatus.APPEAL_DENIED:set(), WorkflowStatus.CANCELLED:set() }

class NotificationService:
    def __init__(self, notifications: NotificationRepository) -> None: self.notifications = notifications
    def notify(self, db: Session, authorization_id: int, event_type: str, message: str, user_id: int | None = None) -> None: self.notifications.create(db, {"authorization_id": authorization_id, "user_id": user_id, "event_type": event_type, "message": message, "metadata_json": {}})
class WorkflowHistoryService:
    def __init__(self, history: WorkflowHistoryRepository) -> None: self.history = history
    def history_for(self, db: Session, workflow_id: int): return self.history.events(db, workflow_id)
class CommentService:
    def __init__(self, history: WorkflowHistoryRepository) -> None: self.history = history
    def add(self, db: Session, workflow, actor, comment: str):
        item=WorkflowComment(workflow_id=workflow.id, author_id=actor.id, author_role=actor.role.value, comment=comment, workflow_stage=workflow.current_status); db.add(item); db.commit(); db.refresh(item); return item
class SubmissionService:
    def set_authorization_status(self, authorization: PriorAuthorization, status: WorkflowStatus) -> None:
        mapping={WorkflowStatus.SUBMITTED:AuthorizationStatus.SUBMITTED,WorkflowStatus.UNDER_PAYER_REVIEW:AuthorizationStatus.PENDING,WorkflowStatus.APPROVED:AuthorizationStatus.APPROVED,WorkflowStatus.DENIED:AuthorizationStatus.DENIED}
        if status in mapping: authorization.status=mapping[status]
class WorkflowService:
    def __init__(self, workflows: WorkflowRepository, history: WorkflowHistoryRepository, notifications: NotificationService, submission: SubmissionService) -> None: self.workflows,self.history,self.notifications,self.submission=workflows,history,notifications,submission
    def get_or_create(self, db: Session, authorization_id: int):
        workflow=self.workflows.by_authorization(db,authorization_id)
        if workflow:return workflow
        if not db.get(PriorAuthorization,authorization_id): raise NotFoundError("Authorization not found")
        workflow=self.workflows.create(db,{"authorization_id":authorization_id,"current_status":WorkflowStatus.DRAFT_GENERATED}); db.add(WorkflowEvent(workflow_id=workflow.id,previous_status=None,current_status=WorkflowStatus.DRAFT_GENERATED,actor_id=None,actor_role="system",notes="Workflow initialized",metadata_json={})); db.commit(); db.refresh(workflow); return workflow
    def advance(self, db: Session, authorization_id: int, target: str, actor, notes: str | None=None, reason: str | None=None, reviewer_id: int | None=None):
        workflow=self.get_or_create(db,authorization_id)
        try: next_status=WorkflowStatus(target)
        except ValueError as exc: raise AppError(422,"Invalid workflow status") from exc
        if next_status in {WorkflowStatus.APPROVED, WorkflowStatus.DENIED, WorkflowStatus.APPEAL_APPROVED, WorkflowStatus.APPEAL_DENIED} and actor.role not in {Role.ADMIN, Role.REVIEWER}:
            raise AppError(403, "Reviewer permission is required for this decision")
        if next_status == WorkflowStatus.SUBMITTED and actor.role not in {Role.ADMIN, Role.PROVIDER}:
            raise AppError(403, "Provider permission is required for submission")
        if actor.role != Role.ADMIN and next_status not in ALLOWED.get(workflow.current_status,set()): raise AppError(409,"Invalid workflow transition")
        previous=workflow.current_status; workflow.previous_status=previous; workflow.current_status=next_status
        if reviewer_id is not None: workflow.assigned_reviewer_id=reviewer_id
        self.submission.set_authorization_status(db.get(PriorAuthorization, authorization_id),next_status)
        db.add(WorkflowEvent(workflow_id=workflow.id,previous_status=previous,current_status=next_status,actor_id=actor.id,actor_role=actor.role.value,notes=notes,reason=reason,metadata_json={}))
        self.notifications.notify(db,authorization_id,next_status.value,f"Authorization moved to {next_status.value.replace('_',' ')}",workflow.assigned_reviewer_id)
        try:
            db.commit()
            db.refresh(workflow)
        except SQLAlchemyError as exc:
            db.rollback()
            logger.exception("Workflow transition persistence failed for authorization_id=%s", authorization_id)
            raise AppError(500, "Unable to persist workflow transition") from exc
        return workflow
    def detail(self, db: Session, authorization_id: int):
        workflow=self.get_or_create(db,authorization_id); return {"workflow":workflow,"events":self.history.events(db,workflow.id),"comments":self.history.comments(db,workflow.id)}
