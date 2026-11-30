from datetime import date, datetime

from pydantic import BaseModel, Field


class DashboardFilters(BaseModel):
    status: str | None = None
    insurance_provider: str | None = None
    patient_id: int | None = None
    reviewer_id: int | None = None
    date_from: date | None = None
    date_to: date | None = None
    search: str | None = Field(default=None, max_length=120)


class DashboardMetric(BaseModel):
    value: int | float | None
    label: str


class DashboardAuthorization(BaseModel):
    id: int
    patient_id: int
    patient_name: str
    insurance_provider: str
    procedure_code: str
    status: str
    created_at: datetime
    updated_at: datetime
    assigned_reviewer: str | None = None
    document_id: int | None = None
    draft_document_id: int | None = None


class DashboardUpload(BaseModel):
    id: int
    filename: str
    patient_name: str
    status: str
    uploaded_at: datetime
    document_id: int


class DashboardActivity(BaseModel):
    id: int
    action: str
    resource: str
    timestamp: datetime
    user_name: str | None = None


class DashboardSearchResult(BaseModel):
    id: int
    kind: str
    title: str
    subtitle: str
    href: str


class DashboardResponse(BaseModel):
    metrics: dict[str, DashboardMetric]
    approval_status_distribution: list[dict[str, int | str]]
    daily_authorization_requests: list[dict[str, int | str]]
    documents_processed: list[dict[str, int | str]]
    insurance_provider_distribution: list[dict[str, int | str]]
    clinical_analysis_activity: list[dict[str, int | str]]
    recent_authorizations: list[DashboardAuthorization]
    recent_uploads: list[DashboardUpload]
    recent_activity: list[DashboardActivity]
    notifications: list[DashboardActivity]
    unread_notification_count: int
    search_results: list[DashboardSearchResult]
