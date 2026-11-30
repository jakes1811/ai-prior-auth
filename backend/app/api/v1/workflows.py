from typing import Annotated
from fastapi import APIRouter, Depends
from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.models import Role, WorkflowStatus
from app.schemas.workflows import AdvanceWorkflow, WorkflowCommentCreate, WorkflowResponse
from app.services.audit import record_audit
from app.services.workflows import CommentService, NotificationService, SubmissionService, WorkflowHistoryService, WorkflowService
from app.repositories.workflows import NotificationRepository, WorkflowHistoryRepository, WorkflowRepository
router=APIRouter(prefix="/workflow",tags=["authorization workflow"])
def service(): return WorkflowService(WorkflowRepository(),WorkflowHistoryRepository(),NotificationService(NotificationRepository()),SubmissionService())
WorkflowDependency=Annotated[WorkflowService,Depends(service)]
def response(db, service, authorization_id):
    detail=service.detail(db,authorization_id); return {"id":detail["workflow"].id,"authorization_id":detail["workflow"].authorization_id,"current_status":detail["workflow"].current_status,"previous_status":detail["workflow"].previous_status,"assigned_reviewer_id":detail["workflow"].assigned_reviewer_id,"created_at":detail["workflow"].created_at,"updated_at":detail["workflow"].updated_at,"events":detail["events"],"comments":detail["comments"]}
@router.post("/{authorization_id}/advance",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.PROVIDER,Role.REVIEWER))])
def advance(authorization_id:int,payload:AdvanceWorkflow,db:DbSession,service:WorkflowDependency,user:CurrentUser): service.advance(db,authorization_id,payload.status,user,payload.notes,payload.reason,payload.assigned_reviewer_id); record_audit(db,user_id=user.id,action="workflow_transition",resource=f"authorizations/{authorization_id}"); db.commit(); return response(db,service,authorization_id)
@router.post("/{authorization_id}/comment",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.PROVIDER,Role.REVIEWER))])
def comment(authorization_id:int,payload:WorkflowCommentCreate,db:DbSession,service:WorkflowDependency,user:CurrentUser): workflow=service.get_or_create(db,authorization_id); CommentService(WorkflowHistoryRepository()).add(db,workflow,user,payload.comment); record_audit(db,user_id=user.id,action="workflow_comment",resource=f"authorizations/{authorization_id}"); db.commit(); return response(db,service,authorization_id)
@router.get("/{authorization_id}",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.PROVIDER,Role.REVIEWER,Role.AUDITOR))])
def get(authorization_id:int,db:DbSession,service:WorkflowDependency): return response(db,service,authorization_id)
@router.get("/{authorization_id}/history",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.PROVIDER,Role.REVIEWER,Role.AUDITOR))])
def history(authorization_id:int,db:DbSession,service:WorkflowDependency): return response(db,service,authorization_id)
def action(status:WorkflowStatus,roles:tuple[Role,...]):
    def endpoint(authorization_id:int,db:DbSession,service:WorkflowDependency,user:CurrentUser): service.advance(db,authorization_id,status.value,user); record_audit(db,user_id=user.id,action=f"workflow_{status.value}",resource=f"authorizations/{authorization_id}"); db.commit(); return response(db,service,authorization_id)
    return endpoint
router.post("/{authorization_id}/submit",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.PROVIDER))])(action(WorkflowStatus.SUBMITTED,(Role.ADMIN,Role.PROVIDER)))
router.post("/{authorization_id}/approve",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.REVIEWER))])(action(WorkflowStatus.APPROVED,(Role.ADMIN,Role.REVIEWER)))
router.post("/{authorization_id}/deny",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.REVIEWER))])(action(WorkflowStatus.DENIED,(Role.ADMIN,Role.REVIEWER)))
router.post("/{authorization_id}/appeal",response_model=WorkflowResponse,dependencies=[Depends(require_roles(Role.ADMIN,Role.PROVIDER))])(action(WorkflowStatus.APPEAL_IN_PROGRESS,(Role.ADMIN,Role.PROVIDER)))
