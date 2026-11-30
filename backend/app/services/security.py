from datetime import datetime, timedelta, timezone
from uuid import uuid4

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import get_settings
from app.core.exceptions import ForbiddenError

password_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return password_context.hash(password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return password_context.verify(plain_password, password_hash)


def create_token(subject: str, token_type: str, expires_delta: timedelta, role: str | None = None) -> tuple[str, str, datetime]:
    expires_at = datetime.now(timezone.utc) + expires_delta
    jti = uuid4().hex
    payload = {"sub": subject, "type": token_type, "jti": jti, "exp": expires_at}
    if role:
        payload["role"] = role
    token = jwt.encode(payload, get_settings().secret_key, algorithm=ALGORITHM)
    return token, jti, expires_at


def decode_token(token: str, expected_type: str) -> dict[str, str]:
    try:
        payload = jwt.decode(token, get_settings().secret_key, algorithms=[ALGORITHM])
    except JWTError as exc:
        raise ForbiddenError("Invalid or expired token") from exc
    if payload.get("type") != expected_type or not payload.get("sub") or not payload.get("jti"):
        raise ForbiddenError("Invalid token type")
    return payload
