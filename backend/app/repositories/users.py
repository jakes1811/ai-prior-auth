from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import RefreshToken, User
from app.repositories.base import Repository


class UserRepository(Repository[User]):
    def __init__(self) -> None:
        super().__init__(User)

    def get_by_email(self, db: Session, email: str) -> User | None:
        return db.scalar(select(User).where(User.email == email.lower()))


class RefreshTokenRepository(Repository[RefreshToken]):
    def __init__(self) -> None:
        super().__init__(RefreshToken)

    def get_by_jti(self, db: Session, jti: str) -> RefreshToken | None:
        return db.scalar(select(RefreshToken).where(RefreshToken.jti == jti))
