# AI Prior Authorization Automation Assistant

Enterprise workflow support for clinical-document extraction, policy-grounded analysis, clinician-editable authorization drafting, AI insights, and auditable authorization lifecycle management.

## Architecture

```mermaid
flowchart LR
  P[Patient] --> D[Secure Document Upload/OCR]
  D --> C[Clinical Analysis]
  C --> R[Policy RAG]
  R --> A[Prior Authorization Draft]
  A --> I[AI Insights]
  I --> W[Workflow and Payer Decision]
```

The FastAPI backend uses SQLAlchemy repositories and services with PostgreSQL/Alembic. The React/Vite frontend consumes versioned `/api/v1` endpoints using JWT authentication and React Query caching.

## Quick start

1. Copy `.env.example` to `backend/.env` and set `DATABASE_URL`, `SECRET_KEY`, and the Azure configuration variables when using AI/RAG.
2. Start the stack: `docker compose up --build`.
3. Apply migrations inside the backend container: `alembic upgrade head`.
4. Open the frontend at `http://localhost:5173`; Swagger is at `http://localhost:8000/docs`.

## Azure configuration

Set `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_API_KEY`, `AZURE_OPENAI_DEPLOYMENT`, `AZURE_OPENAI_EMBEDDING_DEPLOYMENT`, `AZURE_OPENAI_API_VERSION`, `AZURE_SEARCH_ENDPOINT`, `AZURE_SEARCH_API_KEY`, and `AZURE_SEARCH_INDEX`. Credentials remain backend-only.

## Testing

From `backend`: `pytest`. From `frontend`: `npm run build && npm test`.

## Demo walkthrough

Create/select a patient, upload a supported clinical document, extract text, run Clinical Analysis, Policy Interpretation, generate a draft, then generate AI Insights. Create or open the associated authorization workflow, submit it, and complete reviewer approval/denial with comments and an auditable timeline.

Phase 6 adds clinician-controlled, versioned prior-authorization drafts generated only from the stored clinical analysis and cited payer-policy interpretation.

## Prerequisites

- Docker Desktop with Docker Compose, or Python 3.12+, Node.js 20+, PostgreSQL, and Tesseract OCR

## Run with Docker

1. Copy `.env.example` to `.env` and change the database password.
2. From this directory, run `docker compose up --build`.
3. Open http://localhost:5173, http://localhost:8000/docs, or http://localhost:8000/api/v1/health.

Seed demo data in another terminal:

```powershell
docker compose exec backend python -m app.scripts.seed
```

## Run locally

Start PostgreSQL locally, then set `DATABASE_URL=postgresql+psycopg://USER:PASSWORD@localhost:5432/prior_auth` in `backend/.env`.

```powershell
cd backend
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
alembic upgrade head
python -m app.scripts.seed
uvicorn app.main:app --reload
```

```powershell
cd frontend
npm install
npm run dev
```

## Validation

```powershell
cd backend
pytest

cd ../frontend
npm run build
```

## Phase 1 scope

- API versioning, health endpoint, structured error responses, CORS, logging, SQLAlchemy, and Alembic
- JWT access/refresh tokens, bcrypt password hashing, role-based authorization, audit logging, and CRUD APIs
- Protected responsive shell with role-aware navigation and authentication state
- Streamed PDF/DOCX/image document uploads, local storage, extraction metadata, and OCR-ready text output
- Backend-only Azure OpenAI clinical document analysis with prompt files and persisted JSON results
- Azure AI Search policy retrieval, policy indexing, citations, and medical-necessity interpretation
- Editable versioned prior-authorization drafts with JSON and PDF export
- Containerized frontend, backend, and PostgreSQL
