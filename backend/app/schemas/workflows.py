from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.common import ORMModel

class AdvanceWorkflow(BaseModel): status: str; notes: str | None = Field(default=None, max_length=4000); reason: str | None = Field(default=None, max_length=2000); assigned_reviewer_id: int | None = None
class WorkflowCommentCreate(BaseModel): comment: str = Field(min_length=1, max_length=4000)
class WorkflowEventResponse(ORMModel): id: int; previous_status: str | None; current_status: str; actor_id: int | None; actor_role: str; notes: str | None; reason: str | None; metadata_json: dict[str, object]; timestamp: datetime
class WorkflowCommentResponse(ORMModel): id: int; author_id: int; author_role: str; comment: str; workflow_stage: str; created_at: datetime
class WorkflowResponse(ORMModel): id: int; authorization_id: int; current_status: str; previous_status: str | None; assigned_reviewer_id: int | None; created_at: datetime; updated_at: datetime; events: list[WorkflowEventResponse] = []; comments: list[WorkflowCommentResponse] = []
