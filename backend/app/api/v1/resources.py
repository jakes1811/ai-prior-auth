from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import or_, select

from app.api.dependencies import CurrentUser, DbSession, PageParams, require_roles
from app.models import Appeal, AppealStatus, AuthorizationStatus, Patient, Policy, PriorAuthorization, Role, User
from app.schemas.common import Page
from app.schemas.resources import (
    AppealCreate, AppealResponse, AppealUpdate,
    PatientCreate, PatientResponse, PatientUpdate, PolicyCreate, PolicyResponse,
    PolicyUpdate, PriorAuthorizationCreate, PriorAuthorizationResponse, PriorAuthorizationUpdate,
)
from app.services.audit import record_audit
from app.services.resources import appeals, patient_search, patients, policies, policy_search, prior_authorizations

patients_router = APIRouter(prefix="/patients", tags=["patients"])
policies_router = APIRouter(prefix="/policies", tags=["policies"])
authorizations_router = APIRouter(prefix="/prior-authorizations", tags=["prior authorizations"])
appeals_router = APIRouter(prefix="/appeals", tags=["appeals"])

read_roles = [Depends(require_roles(Role.ADMIN, Role.PROVIDER, Role.REVIEWER))]
write_roles = [Depends(require_roles(Role.ADMIN, Role.PROVIDER))]
policy_write_roles = [Depends(require_roles(Role.ADMIN, Role.REVIEWER))]


@patients_router.get("", response_model=Page[PatientResponse], dependencies=read_roles)
def list_patients(db: DbSession, page: PageParams, search: str | None = None, insurance_provider: str | None = None) -> Page[PatientResponse]:
    offset, limit = page
    items, total = patients.list(db, offset=offset, limit=limit, statement=patient_search(search, insurance_provider))
    return Page(items=items, total=total, offset=offset, limit=limit)


@patients_router.post("", response_model=PatientResponse, status_code=status.HTTP_201_CREATED, dependencies=write_roles)
def create_patient(payload: PatientCreate, db: DbSession, current_user: CurrentUser) -> Patient:
    if patients.repository.list(db, offset=0, limit=1, statement=select(Patient).where(Patient.mrn == payload.mrn))[1]:
        raise HTTPException(status_code=409, detail="MRN already exists")
    patient = patients.create(db, payload.model_dump())
    record_audit(db, user_id=current_user.id, action="create", resource=f"patients/{patient.id}")
    db.commit()
    return patient


@patients_router.get("/{patient_id}", response_model=PatientResponse, dependencies=read_roles)
def get_patient(patient_id: int, db: DbSession) -> Patient:
    return patients.get(db, patient_id)


@patients_router.patch("/{patient_id}", response_model=PatientResponse, dependencies=write_roles)
def update_patient(patient_id: int, payload: PatientUpdate, db: DbSession, current_user: CurrentUser) -> Patient:
    patient = patients.update(db, patient_id, payload.model_dump(exclude_unset=True))
    record_audit(db, user_id=current_user.id, action="update", resource=f"patients/{patient_id}")
    db.commit()
    return patient


@patients_router.delete("/{patient_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_roles(Role.ADMIN))])
def delete_patient(patient_id: int, db: DbSession, current_user: CurrentUser) -> None:
    patients.delete(db, patient_id)
    record_audit(db, user_id=current_user.id, action="delete", resource=f"patients/{patient_id}")
    db.commit()


@policies_router.get("", response_model=Page[PolicyResponse], dependencies=read_roles)
def list_policies(db: DbSession, page: PageParams, search: str | None = None, payer: str | None = None, category: str | None = None) -> Page[PolicyResponse]:
    offset, limit = page
    items, total = policies.list(db, offset=offset, limit=limit, statement=policy_search(search, payer, category))
    return Page(items=items, total=total, offset=offset, limit=limit)


@policies_router.post("", response_model=PolicyResponse, status_code=status.HTTP_201_CREATED, dependencies=policy_write_roles)
def create_policy(payload: PolicyCreate, db: DbSession, current_user: CurrentUser) -> Policy:
    policy = policies.create(db, payload.model_dump())
    record_audit(db, user_id=current_user.id, action="create", resource=f"policies/{policy.id}")
    db.commit()
    return policy


@policies_router.get("/{policy_id}", response_model=PolicyResponse, dependencies=read_roles)
def get_policy(policy_id: int, db: DbSession) -> Policy:
    return policies.get(db, policy_id)


@policies_router.patch("/{policy_id}", response_model=PolicyResponse, dependencies=policy_write_roles)
def update_policy(policy_id: int, payload: PolicyUpdate, db: DbSession, current_user: CurrentUser) -> Policy:
    policy = policies.update(db, policy_id, payload.model_dump(exclude_unset=True))
    record_audit(db, user_id=current_user.id, action="update", resource=f"policies/{policy_id}")
    db.commit()
    return policy


@policies_router.delete("/{policy_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_roles(Role.ADMIN))])
def delete_policy(policy_id: int, db: DbSession, current_user: CurrentUser) -> None:
    policies.delete(db, policy_id)
    record_audit(db, user_id=current_user.id, action="delete", resource=f"policies/{policy_id}")
    db.commit()


def _authorize_provider_access(authorization: PriorAuthorization, user: User) -> None:
    if user.role == Role.PROVIDER and authorization.provider_id != user.id:
        raise HTTPException(status_code=403, detail="Providers can only modify their own prior authorizations")


@authorizations_router.get("", response_model=Page[PriorAuthorizationResponse], dependencies=read_roles)
def list_authorizations(db: DbSession, page: PageParams, current_user: CurrentUser, patient_id: int | None = None, provider_id: int | None = None, status_filter: AuthorizationStatus | None = None, search: str | None = None) -> Page[PriorAuthorizationResponse]:
    offset, limit = page
    statement = select(PriorAuthorization).order_by(PriorAuthorization.updated_at.desc())
    if current_user.role == Role.PROVIDER:
        statement = statement.where(PriorAuthorization.provider_id == current_user.id)
    elif provider_id:
        statement = statement.where(PriorAuthorization.provider_id == provider_id)
    if patient_id:
        statement = statement.where(PriorAuthorization.patient_id == patient_id)
    if status_filter:
        statement = statement.where(PriorAuthorization.status == status_filter)
    if search:
        statement = statement.where(or_(PriorAuthorization.diagnosis_code.ilike(f"%{search}%"), PriorAuthorization.procedure_code.ilike(f"%{search}%")))
    items, total = prior_authorizations.list(db, offset=offset, limit=limit, statement=statement)
    return Page(items=items, total=total, offset=offset, limit=limit)


@authorizations_router.post("", response_model=PriorAuthorizationResponse, status_code=status.HTTP_201_CREATED, dependencies=write_roles)
def create_authorization(payload: PriorAuthorizationCreate, db: DbSession, current_user: CurrentUser) -> PriorAuthorization:
    patients.get(db, payload.patient_id)
    provider_id = current_user.id if current_user.role == Role.PROVIDER else (payload.provider_id or current_user.id)
    authorization = prior_authorizations.create(db, {**payload.model_dump(exclude={"provider_id"}), "provider_id": provider_id})
    record_audit(db, user_id=current_user.id, action="create", resource=f"prior-authorizations/{authorization.id}")
    db.commit()
    return authorization


@authorizations_router.get("/{authorization_id}", response_model=PriorAuthorizationResponse, dependencies=read_roles)
def get_authorization(authorization_id: int, db: DbSession, current_user: CurrentUser) -> PriorAuthorization:
    authorization = prior_authorizations.get(db, authorization_id)
    _authorize_provider_access(authorization, current_user)
    return authorization


@authorizations_router.patch("/{authorization_id}", response_model=PriorAuthorizationResponse, dependencies=write_roles)
def update_authorization(authorization_id: int, payload: PriorAuthorizationUpdate, db: DbSession, current_user: CurrentUser) -> PriorAuthorization:
    authorization = prior_authorizations.get(db, authorization_id)
    _authorize_provider_access(authorization, current_user)
    updated = prior_authorizations.update(db, authorization_id, payload.model_dump(exclude_unset=True))
    record_audit(db, user_id=current_user.id, action="update", resource=f"prior-authorizations/{authorization_id}")
    db.commit()
    return updated


@authorizations_router.delete("/{authorization_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_roles(Role.ADMIN))])
def delete_authorization(authorization_id: int, db: DbSession, current_user: CurrentUser) -> None:
    prior_authorizations.delete(db, authorization_id)
    record_audit(db, user_id=current_user.id, action="delete", resource=f"prior-authorizations/{authorization_id}")
    db.commit()


@appeals_router.get("", response_model=Page[AppealResponse], dependencies=read_roles)
def list_appeals(db: DbSession, page: PageParams, authorization_id: int | None = None, status_filter: AppealStatus | None = None, search: str | None = None) -> Page[AppealResponse]:
    offset, limit = page
    statement = select(Appeal).order_by(Appeal.created_at.desc())
    if authorization_id:
        statement = statement.where(Appeal.authorization_id == authorization_id)
    if status_filter:
        statement = statement.where(Appeal.status == status_filter)
    if search:
        statement = statement.where(Appeal.appeal_text.ilike(f"%{search}%"))
    items, total = appeals.list(db, offset=offset, limit=limit, statement=statement)
    return Page(items=items, total=total, offset=offset, limit=limit)


@appeals_router.post("", response_model=AppealResponse, status_code=status.HTTP_201_CREATED, dependencies=write_roles)
def create_appeal(payload: AppealCreate, db: DbSession, current_user: CurrentUser) -> Appeal:
    authorization = prior_authorizations.get(db, payload.authorization_id)
    _authorize_provider_access(authorization, current_user)
    appeal = appeals.create(db, payload.model_dump())
    record_audit(db, user_id=current_user.id, action="create", resource=f"appeals/{appeal.id}")
    db.commit()
    return appeal


@appeals_router.get("/{appeal_id}", response_model=AppealResponse, dependencies=read_roles)
def get_appeal(appeal_id: int, db: DbSession) -> Appeal:
    return appeals.get(db, appeal_id)


@appeals_router.patch("/{appeal_id}", response_model=AppealResponse, dependencies=write_roles)
def update_appeal(appeal_id: int, payload: AppealUpdate, db: DbSession, current_user: CurrentUser) -> Appeal:
    appeal = appeals.get(db, appeal_id)
    _authorize_provider_access(appeal.authorization, current_user)
    updated = appeals.update(db, appeal_id, payload.model_dump(exclude_unset=True))
    record_audit(db, user_id=current_user.id, action="update", resource=f"appeals/{appeal_id}")
    db.commit()
    return updated


@appeals_router.delete("/{appeal_id}", status_code=status.HTTP_204_NO_CONTENT, dependencies=[Depends(require_roles(Role.ADMIN))])
def delete_appeal(appeal_id: int, db: DbSession, current_user: CurrentUser) -> None:
    appeals.delete(db, appeal_id)
    record_audit(db, user_id=current_user.id, action="delete", resource=f"appeals/{appeal_id}")
    db.commit()
