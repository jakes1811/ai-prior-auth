from pathlib import Path
from typing import Annotated
from uuid import uuid4
from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.core.exceptions import AppError
from app.models import Policy, Role
from app.services.audit import record_audit
from app.services.policy_service import PolicyService, get_policy_service

router = APIRouter(prefix="/policies", tags=["policy indexing"])
PolicyServiceDependency = Annotated[PolicyService, Depends(get_policy_service)]

@router.post("/upload", response_model=dict[str, int], status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(Role.ADMIN, Role.REVIEWER))])
async def upload_policy(db: DbSession, service: PolicyServiceDependency, current_user: CurrentUser, payer: Annotated[str, Form(min_length=1)], title: Annotated[str, Form(min_length=1)], category: Annotated[str, Form(min_length=1)], file: Annotated[UploadFile, File()]) -> dict[str, int]:
    if not file.filename or Path(file.filename).suffix.lower() != ".pdf" or file.content_type != "application/pdf": raise AppError(415, "Only PDF policy documents are supported")
    content = await file.read()
    if not content.startswith(b"%PDF-"): raise AppError(415, "Policy file is not a valid PDF")
    filename = f"{uuid4().hex}.pdf"; path = service.settings.policy_storage_dir / filename; path.write_bytes(content)
    policy = Policy(payer=payer, title=title, category=category, source=f"policies/{filename}"); db.add(policy); db.flush(); record_audit(db, user_id=current_user.id, action="upload_policy", resource=f"policies/{policy.id}"); db.commit()
    return {"policy_id": policy.id}

@router.post("/index", response_model=dict[str, int], dependencies=[Depends(require_roles(Role.ADMIN, Role.REVIEWER))])
def index_policies(db: DbSession, service: PolicyServiceDependency, current_user: CurrentUser) -> dict[str, int]:
    count = service.index_policies(db); record_audit(db, user_id=current_user.id, action="index_policies", resource="policies"); db.commit(); return {"indexed_chunks": count}
