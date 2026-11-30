from fastapi import APIRouter, Depends, status
from fastapi.security import OAuth2PasswordRequestForm

from app.api.dependencies import CurrentUser, DbSession, require_roles
from app.models import Role
from app.schemas.auth import RefreshTokenRequest, TokenPair, UserRegistration, UserResponse
from app.services.auth import AuthService
from app.services.audit import record_audit

router = APIRouter(prefix="/auth", tags=["authentication"])
service = AuthService()


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED, dependencies=[Depends(require_roles(Role.ADMIN))])
def register(payload: UserRegistration, db: DbSession, current_user: CurrentUser) -> UserResponse:
    user = service.register(db, payload)
    record_audit(db, user_id=current_user.id, action="create", resource=f"users/{user.id}")
    db.commit()
    return user


@router.post("/login", response_model=TokenPair)
def login(db: DbSession, form_data: OAuth2PasswordRequestForm = Depends()) -> TokenPair:
    user = service.authenticate(db, form_data.username, form_data.password)
    record_audit(db, user_id=user.id, action="login", resource="auth/session")
    return service.issue_tokens(db, user)


@router.get("/me", response_model=UserResponse)
def current_user(current_user: CurrentUser) -> UserResponse:
    return current_user


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshTokenRequest, db: DbSession) -> TokenPair:
    tokens = service.refresh(db, payload.refresh_token)
    return tokens


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(payload: RefreshTokenRequest, db: DbSession, current_user: CurrentUser) -> None:
    service.logout(db, payload.refresh_token, current_user.id)
    record_audit(db, user_id=current_user.id, action="logout", resource="auth/session")
    db.commit()
