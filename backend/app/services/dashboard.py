from collections import Counter, defaultdict
from datetime import date, datetime, time, timedelta

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models import AuditLog, AuthorizationStatus, ClinicalAnalysis, Document, DocumentStatus, Patient, PriorAuthorization, PriorAuthorizationDraft, RAGAnalysis, User
from app.schemas.dashboard import DashboardActivity, DashboardAuthorization, DashboardFilters, DashboardMetric, DashboardResponse, DashboardSearchResult, DashboardUpload


class DashboardService:
    """Read-only composition of existing clinical workflow records for the operations dashboard."""

    def get_dashboard(self, db: Session, filters: DashboardFilters) -> DashboardResponse:
        auth_statement = self._authorization_statement(filters)
        authorizations = db.scalars(auth_statement.options(joinedload(PriorAuthorization.patient), joinedload(PriorAuthorization.provider))).unique().all()
        document_statement = self._document_statement(filters)
        documents = db.scalars(document_statement.options(joinedload(Document.patient))).unique().all()

        today = date.today()
        analyses = db.scalars(select(ClinicalAnalysis)).all()
        rag_analyses = db.scalars(select(RAGAnalysis)).all()
        drafts = db.scalars(select(PriorAuthorizationDraft)).all()
        processing_values = [value for value in [*(item.processing_time for item in analyses), *(item.processing_time for item in rag_analyses)] if value is not None]
        today_authorizations = [item for item in authorizations if item.updated_at and item.updated_at.date() == today]

        metrics = {
            "total_prior_authorizations": DashboardMetric(value=len(authorizations), label="Total Prior Authorizations"),
            "pending_prior_authorizations": DashboardMetric(value=sum(item.status in {AuthorizationStatus.PENDING, AuthorizationStatus.SUBMITTED} for item in authorizations), label="Pending Prior Authorizations"),
            "approved_today": DashboardMetric(value=sum(item.status == AuthorizationStatus.APPROVED for item in today_authorizations), label="Approved Today"),
            "denied_today": DashboardMetric(value=sum(item.status == AuthorizationStatus.DENIED for item in today_authorizations), label="Denied Today"),
            "documents_uploaded": DashboardMetric(value=len(documents), label="Documents Uploaded"),
            "documents_awaiting_review": DashboardMetric(value=sum(item.status != DocumentStatus.EXTRACTED for item in documents), label="Documents Awaiting Review"),
            "clinical_analyses_completed": DashboardMetric(value=len(analyses), label="Clinical Analyses Completed"),
            "policy_interpretations_completed": DashboardMetric(value=len(rag_analyses), label="Policy Interpretations Completed"),
            "prior_authorization_drafts_generated": DashboardMetric(value=len(drafts), label="Prior Authorization Drafts Generated"),
            "average_processing_time": DashboardMetric(value=round(sum(processing_values) / len(processing_values), 2) if processing_values else None, label="Average Processing Time (s)"),
            "average_ai_processing_time": DashboardMetric(value=round(sum(processing_values) / len(processing_values), 2) if processing_values else None, label="Average AI Processing Time (s)"),
        }

        draft_document_ids = {draft.document_id for draft in drafts}
        latest_documents = self._latest_document_ids(documents)
        recent_authorizations = [DashboardAuthorization(
            id=item.id, patient_id=item.patient_id, patient_name=f"{item.patient.first_name} {item.patient.last_name}",
            insurance_provider=item.patient.insurance_provider, procedure_code=item.procedure_code, status=item.status.value,
            created_at=item.created_at, updated_at=item.updated_at, assigned_reviewer=item.provider.full_name if item.provider else None,
            document_id=latest_documents.get(item.patient_id), draft_document_id=next((document_id for document_id in draft_document_ids if document_id == latest_documents.get(item.patient_id)), None),
        ) for item in sorted(authorizations, key=lambda item: item.updated_at, reverse=True)[:8]]
        recent_uploads = [DashboardUpload(id=item.id, document_id=item.id, filename=item.original_filename,
            patient_name=f"{item.patient.first_name} {item.patient.last_name}", status=item.status.value, uploaded_at=item.uploaded_at)
            for item in sorted(documents, key=lambda item: item.uploaded_at, reverse=True)[:5]]
        activity = self._activity(db)
        return DashboardResponse(
            metrics=metrics,
            approval_status_distribution=self._status_distribution(authorizations),
            daily_authorization_requests=self._daily_counts(authorizations, "created_at"),
            documents_processed=self._daily_counts([item for item in documents if item.extracted_at], "extracted_at"),
            insurance_provider_distribution=self._insurance_distribution(authorizations),
            clinical_analysis_activity=self._daily_counts(analyses, "created_at"),
            recent_authorizations=recent_authorizations,
            recent_uploads=recent_uploads,
            recent_activity=activity[:12],
            notifications=activity[:8],
            unread_notification_count=sum(item.timestamp.date() == today for item in activity),
            search_results=self._search(db, filters.search),
        )

    @staticmethod
    def _authorization_statement(filters: DashboardFilters) -> Select[tuple[PriorAuthorization]]:
        statement = select(PriorAuthorization).join(Patient)
        if filters.status:
            statement = statement.where(PriorAuthorization.status == filters.status)
        if filters.insurance_provider:
            statement = statement.where(Patient.insurance_provider.ilike(f"%{filters.insurance_provider}%"))
        if filters.patient_id:
            statement = statement.where(PriorAuthorization.patient_id == filters.patient_id)
        if filters.reviewer_id:
            statement = statement.where(PriorAuthorization.provider_id == filters.reviewer_id)
        if filters.date_from:
            statement = statement.where(PriorAuthorization.created_at >= datetime.combine(filters.date_from, time.min))
        if filters.date_to:
            statement = statement.where(PriorAuthorization.created_at <= datetime.combine(filters.date_to, time.max))
        return statement

    @staticmethod
    def _document_statement(filters: DashboardFilters) -> Select[tuple[Document]]:
        statement = select(Document).join(Patient)
        if filters.patient_id:
            statement = statement.where(Document.patient_id == filters.patient_id)
        if filters.insurance_provider:
            statement = statement.where(Patient.insurance_provider.ilike(f"%{filters.insurance_provider}%"))
        if filters.date_from:
            statement = statement.where(Document.uploaded_at >= datetime.combine(filters.date_from, time.min))
        if filters.date_to:
            statement = statement.where(Document.uploaded_at <= datetime.combine(filters.date_to, time.max))
        return statement

    @staticmethod
    def _daily_counts(records: list[object], attribute: str) -> list[dict[str, int | str]]:
        days = [(date.today() - timedelta(days=index)) for index in range(6, -1, -1)]
        counts: Counter[date] = Counter(getattr(record, attribute).date() for record in records if getattr(record, attribute, None))
        return [{"date": item.isoformat(), "count": counts[item]} for item in days]

    @staticmethod
    def _status_distribution(authorizations: list[PriorAuthorization]) -> list[dict[str, int | str]]:
        counts = Counter(item.status.value for item in authorizations)
        return [{"name": name.replace("_", " ").title(), "value": value} for name, value in sorted(counts.items())]

    @staticmethod
    def _insurance_distribution(authorizations: list[PriorAuthorization]) -> list[dict[str, int | str]]:
        counts = Counter(item.patient.insurance_provider for item in authorizations if item.patient)
        return [{"name": name, "value": value} for name, value in counts.most_common(6)]

    @staticmethod
    def _latest_document_ids(documents: list[Document]) -> dict[int, int]:
        latest: dict[int, Document] = {}
        for document in documents:
            if document.patient_id not in latest or document.uploaded_at > latest[document.patient_id].uploaded_at:
                latest[document.patient_id] = document
        return {patient_id: document.id for patient_id, document in latest.items()}

    @staticmethod
    def _activity(db: Session) -> list[DashboardActivity]:
        rows = db.execute(select(AuditLog, User.full_name).outerjoin(User, AuditLog.user_id == User.id).order_by(AuditLog.timestamp.desc()).limit(30)).all()
        return [DashboardActivity(id=audit.id, action=audit.action.replace("_", " ").title(), resource=audit.resource, timestamp=audit.timestamp, user_name=name) for audit, name in rows]

    @staticmethod
    def _search(db: Session, term: str | None) -> list[DashboardSearchResult]:
        if not term or not term.strip():
            return []
        pattern = f"%{term.strip()}%"
        results: list[DashboardSearchResult] = []
        patients = db.scalars(select(Patient).where(or_(Patient.first_name.ilike(pattern), Patient.last_name.ilike(pattern), Patient.mrn.ilike(pattern), Patient.insurance_provider.ilike(pattern))).limit(6)).all()
        results.extend(DashboardSearchResult(id=item.id, kind="Patient", title=f"{item.first_name} {item.last_name}", subtitle=f"MRN {item.mrn} · {item.insurance_provider}", href="/patients") for item in patients)
        documents = db.scalars(select(Document).where(or_(Document.filename.ilike(pattern), Document.original_filename.ilike(pattern))).limit(6)).all()
        results.extend(DashboardSearchResult(id=item.id, kind="Document", title=item.original_filename, subtitle="Patient document", href=f"/documents/{item.id}") for item in documents)
        authorizations = db.scalars(select(PriorAuthorization).where(or_(PriorAuthorization.procedure_code.ilike(pattern), PriorAuthorization.diagnosis_code.ilike(pattern))).limit(6)).all()
        results.extend(DashboardSearchResult(id=item.id, kind="Authorization", title=f"Authorization #{item.id}", subtitle=f"{item.procedure_code} · {item.status.value}", href="/history") for item in authorizations)
        return results[:12]
