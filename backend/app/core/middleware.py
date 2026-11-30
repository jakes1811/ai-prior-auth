from collections.abc import Awaitable, Callable

from fastapi import Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import Response

from app.services.security import decode_token


class RoleAuthorizationMiddleware(BaseHTTPMiddleware):
    """Reject unauthenticated requests early and enforce coarse route-level roles.

    Route dependencies still load the active user from the database, which makes
    role changes and account deactivation effective immediately.
    """

    public_paths = {"/api/v1/health"}
    role_rules = {
        "/api/v1/users": {"admin"},
        "/api/v1/patients": {"admin", "provider", "reviewer"},
        "/api/v1/documents": {"admin", "provider", "reviewer"},
        "/api/v1/policies": {"admin", "provider", "reviewer"},
        "/api/v1/prior-authorizations": {"admin", "provider", "reviewer"},
        "/api/v1/appeals": {"admin", "provider", "reviewer"},
        "/api/v1/analysis": {"admin", "provider", "reviewer"},
        "/api/v1/prior-auth": {"admin", "provider", "reviewer"},
    }

    async def dispatch(self, request: Request, call_next: Callable[[Request], Awaitable[Response]]) -> Response:
        path = request.url.path
        if request.method == "OPTIONS" or path in self.public_paths or path.startswith("/api/v1/auth") or not path.startswith("/api/v1/"):
            return await call_next(request)
        allowed_roles = next((roles for prefix, roles in self.role_rules.items() if path.startswith(prefix)), None)
        if allowed_roles is None:
            return await call_next(request)
        header = request.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return JSONResponse(status_code=401, content={"detail": "Authentication required"}, headers={"WWW-Authenticate": "Bearer"})
        try:
            payload = decode_token(header.removeprefix("Bearer "), "access")
        except Exception:
            return JSONResponse(status_code=401, content={"detail": "Invalid authentication credentials"}, headers={"WWW-Authenticate": "Bearer"})
        if payload.get("role") not in allowed_roles:
            return JSONResponse(status_code=403, content={"detail": "Insufficient permissions"})
        request.state.token_payload = payload
        return await call_next(request)
