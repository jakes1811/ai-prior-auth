from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select

from app.api.dependencies import CurrentUser, DbSession, PageParams, require_roles
from app.models import Role, User
from app.repositories.users import UserRepository
from app.schemas.auth import UserResponse, UserUpdate
from app.schemas.common import Page
from app.services.audit import record_audit

router = APIRouter(prefix="/users", tags=["users"], dependencies=[Depends(require_roles(Role.ADMIN))])
repository = UserRepository()


@router.get("", response_model=Page[UserResponse])
def list_users(db: DbSession, page: PageParams, search: str | None = None, role: Role | None = None) -> Page[UserResponse]:
    offset, limit = page
    statement = select(User).order_by(User.created_at.desc())
    if search:
        statement = statement.where(or_(User.full_name.ilike(f"%{search}%"), User.email.ilike(f"%{search}%")))
    if role:
        statement = statement.where(User.role == role)
    items, total = repository.list(db, offset=offset, limit=limit, statement=statement)
    return Page(items=items, total=total, offset=offset, limit=limit)


@router.get("/{user_id}", response_model=UserResponse)
def get_user(user_id: int, db: DbSession) -> User:
    user = repository.get(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.patch("/{user_id}", response_model=UserResponse)
def update_user(user_id: int, payload: UserUpdate, db: DbSession, current_user: CurrentUser) -> User:
    user = repository.get(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    updated = repository.update(db, user, payload.model_dump(exclude_unset=True))
    record_audit(db, user_id=current_user.id, action="update", resource=f"users/{user_id}")
    db.commit()
    return updated


@router.delete("/{user_id}", status_code=status.HTTP_204_NO_CONTENT)
def deactivate_user(user_id: int, db: DbSession, current_user: CurrentUser) -> None:
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="You cannot deactivate your own account")
    user = repository.get(db, user_id)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.is_active = False
    record_audit(db, user_id=current_user.id, action="deactivate", resource=f"users/{user_id}")
    db.commit()
