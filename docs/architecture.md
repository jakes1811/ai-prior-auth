# Architecture and workflow

```mermaid
erDiagram
  USERS ||--o{ DOCUMENTS : uploads
  PATIENTS ||--o{ DOCUMENTS : owns
  PATIENTS ||--o{ PRIOR_AUTHORIZATIONS : has
  PRIOR_AUTHORIZATIONS ||--|| AUTHORIZATION_WORKFLOWS : lifecycle
  AUTHORIZATION_WORKFLOWS ||--o{ WORKFLOW_EVENTS : records
  AUTHORIZATION_WORKFLOWS ||--o{ WORKFLOW_COMMENTS : contains
  PRIOR_AUTHORIZATIONS ||--o{ NOTIFICATION_EVENTS : emits
```

The application never submits to a payer or makes a final clinical decision. GPT-driven outputs are decision support only and are grounded in stored clinical analysis, RAG policy evidence, and clinician-approved draft content. Workflow events and audit logs retain actor, role, status, and timestamp.

## Deployment checklist

- Use a production PostgreSQL database and managed secret store.
- Set a strong `SECRET_KEY`, restricted `CORS_ORIGINS`, and Azure credentials only in backend runtime configuration.
- Run `alembic upgrade head` before releasing.
- Configure HTTPS, backups, audit-log retention, access reviews, and PHI-safe logging.
