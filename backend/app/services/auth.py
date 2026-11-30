from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.exceptions import ConflictError, ForbiddenError, NotFoundError
from app.models import RefreshToken, User
from app.repositories.users import RefreshTokenRepository, UserRepository
from app.schemas.auth import TokenPair, UserRegistration
from app.services.security import create_token, decode_token, hash_password, verify_password


class AuthService:
    def __init__(self) -> None:
        self.users = UserRepository()
        self.refresh_tokens = RefreshTokenRepository()

    def register(self, db: Session, payload: UserRegistration) -> User:
        if self.users.get_by_email(db, str(payload.email)):
            raise ConflictError("A user with this email already exists")
        user = self.users.create(db, {**payload.model_dump(exclude={"password"}), "email": str(payload.email).lower(), "password_hash": hash_password(payload.password)})
        return user

    def authenticate(self, db: Session, email: str, password: str) -> User:
        user = self.users.get_by_email(db, email)
        if not user or not verify_password(password, user.password_hash) or not user.is_active:
            raise ForbiddenError("Incorrect email or password")
        return user

    def issue_tokens(self, db: Session, user: User) -> TokenPair:
        settings = get_settings()
        access_token, _, _ = create_token(str(user.id), "access", timedelta(minutes=settings.access_token_expire_minutes), str(user.role))
        refresh_token, jti, expires_at = create_token(str(user.id), "refresh", timedelta(days=settings.refresh_token_expire_days))
        self.refresh_tokens.create(db, {"user_id": user.id, "jti": jti, "expires_at": expires_at})
        return TokenPair(access_token=access_token, refresh_token=refresh_token)

    def refresh(self, db: Session, raw_token: str) -> TokenPair:
        payload = decode_token(raw_token, "refresh")
        token = self.refresh_tokens.get_by_jti(db, payload["jti"])
        expires_at = token.expires_at if token else None
        if expires_at and expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if not token or token.revoked_at or not expires_at or expires_at <= datetime.now(timezone.utc):
            raise ForbiddenError("Refresh token is invalid or revoked")
        user = self.users.get(db, int(payload["sub"]))
        if not user or not user.is_active:
            raise ForbiddenError("User is no longer active")
        token.revoked_at = datetime.now(timezone.utc)
        return self.issue_tokens(db, user)

    def logout(self, db: Session, raw_token: str, user_id: int) -> None:
        payload = decode_token(raw_token, "refresh")
        if int(payload["sub"]) != user_id:
            raise ForbiddenError("Refresh token does not belong to the authenticated user")
        token = self.refresh_tokens.get_by_jti(db, payload["jti"])
        if not token:
            raise NotFoundError("Refresh token not found")
        token.revoked_at = datetime.now(timezone.utc)
