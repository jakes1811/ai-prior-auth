from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.auth import router as auth_router
from app.api.v1.analyses import router as analyses_router
from app.api.v1.rag import router as rag_router
from app.api.v1.policy_index import router as policy_index_router
from app.api.v1.prior_auth import router as prior_auth_router
from app.api.v1.documents import router as documents_router
from app.api.v1.resources import appeals_router, authorizations_router, patients_router, policies_router
from app.api.v1.users import router as users_router
from app.api.v1.dashboard import router as dashboard_router
from app.api.v1.ai_insights import router as ai_insights_router
from app.api.v1.workflows import router as workflows_router

api_router = APIRouter()
api_router.include_router(health_router)
api_router.include_router(auth_router)
api_router.include_router(analyses_router)
api_router.include_router(rag_router)
api_router.include_router(policy_index_router)
api_router.include_router(prior_auth_router)
api_router.include_router(users_router)
api_router.include_router(patients_router)
api_router.include_router(documents_router)
api_router.include_router(policies_router)
api_router.include_router(authorizations_router)
api_router.include_router(appeals_router)
api_router.include_router(dashboard_router)
api_router.include_router(ai_insights_router)
api_router.include_router(workflows_router)
