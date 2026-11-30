from datetime import date, datetime

from pydantic import BaseModel, Field

from app.models import AppealStatus, AuthorizationStatus
from app.schemas.common import ORMModel


class PatientCreate(ORMModel):
    first_name: str = Field(min_length=1, max_length=100)
    last_name: str = Field(min_length=1, max_length=100)
    dob: date
    gender: str = Field(min_length=1, max_length=50)
    mrn: str = Field(min_length=1, max_length=100)
    insurance_provider: str = Field(min_length=1, max_length=255)


class PatientUpdate(BaseModel):
    first_name: str | None = Field(default=None, min_length=1, max_length=100)
    last_name: str | None = Field(default=None, min_length=1, max_length=100)
    dob: date | None = None
    gender: str | None = Field(default=None, min_length=1, max_length=50)
    mrn: str | None = Field(default=None, min_length=1, max_length=100)
    insurance_provider: str | None = Field(default=None, min_length=1, max_length=255)


class PatientResponse(PatientCreate):
    id: int
    created_at: datetime


class PolicyCreate(ORMModel):
    payer: str = Field(min_length=1, max_length=255)
    title: str = Field(min_length=1, max_length=500)
    category: str = Field(min_length=1, max_length=255)
    source: str = Field(min_length=1, max_length=1024)


class PolicyUpdate(BaseModel):
    payer: str | None = Field(default=None, min_length=1, max_length=255)
    title: str | None = Field(default=None, min_length=1, max_length=500)
    category: str | None = Field(default=None, min_length=1, max_length=255)
    source: str | None = Field(default=None, min_length=1, max_length=1024)


class PolicyResponse(PolicyCreate):
    id: int
    created_at: datetime


class PriorAuthorizationCreate(ORMModel):
    patient_id: int = Field(gt=0)
    provider_id: int | None = Field(default=None, gt=0)
    status: AuthorizationStatus = AuthorizationStatus.DRAFT
    diagnosis_code: str = Field(min_length=1, max_length=32)
    procedure_code: str = Field(min_length=1, max_length=32)
    approval_probability: float | None = Field(default=None, ge=0, le=1)


class PriorAuthorizationUpdate(BaseModel):
    status: AuthorizationStatus | None = None
    diagnosis_code: str | None = Field(default=None, min_length=1, max_length=32)
    procedure_code: str | None = Field(default=None, min_length=1, max_length=32)
    approval_probability: float | None = Field(default=None, ge=0, le=1)


class PriorAuthorizationResponse(PriorAuthorizationCreate):
    id: int
    provider_id: int
    created_at: datetime
    updated_at: datetime


class AppealCreate(ORMModel):
    authorization_id: int = Field(gt=0)
    appeal_text: str = Field(min_length=1)
    status: AppealStatus = AppealStatus.DRAFT


class AppealUpdate(BaseModel):
    appeal_text: str | None = Field(default=None, min_length=1)
    status: AppealStatus | None = None


class AppealResponse(AppealCreate):
    id: int
    created_at: datetime
