from datetime import date

from fastapi import APIRouter, Depends, Query

from app.api.dependencies import CurrentUser, DbSession
from app.models import Role
from app.schemas.dashboard import DashboardFilters, DashboardResponse
from app.services.dashboard import DashboardService

router = APIRouter(prefix="/dashboard", tags=["dashboard"])


@router.get("", response_model=DashboardResponse)
def get_dashboard(
    db: DbSession,
    _: CurrentUser,
    status: str | None = None,
    insurance_provider: str | None = None,
    patient_id: int | None = Query(default=None, ge=1),
    reviewer_id: int | None = Query(default=None, ge=1),
    date_from: date | None = None,
    date_to: date | None = None,
    search: str | None = Query(default=None, max_length=120),
) -> DashboardResponse:
    """Return a read-only operational view over existing workflow records."""
    return DashboardService().get_dashboard(db, DashboardFilters(
        status=status, insurance_provider=insurance_provider, patient_id=patient_id,
        reviewer_id=reviewer_id, date_from=date_from, date_to=date_to, search=search,
    ))
