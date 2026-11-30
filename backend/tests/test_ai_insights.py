from datetime import date
from pathlib import Path

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.api.v1.ai_insights import get_ai_insight_service
from app.main import app
from app.models import ClinicalAnalysis, Document, DocumentStatus, Patient, PriorAuthorizationDraft, RAGAnalysis
from app.repositories.approval_predictions import ApprovalPredictionRepository
from app.repositories.authorization_drafts import AuthorizationRepository
from app.repositories.clinical_analyses import ClinicalAnalysisRepository
from app.repositories.rag import RAGAnalysisRepository
from app.services.ai_insights import AIInsightService
from app.services.prompt_manager import PromptLoader


class MockAzureOpenAI:
    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, object]:
        assert "policy citations" in user_prompt
        return {
            "approval_probability": 0.74, "confidence": "Medium", "risk_level": "Medium", "approval_summary": "Evidence partially matches the policy.",
            "missing_documents": ["Physical therapy notes"], "recommended_documents": ["Physical therapy notes"], "missing_clinical_information": [],
            "recommendations": ["Attach documented conservative treatment."], "policy_gaps": ["Conservative treatment documentation is missing."],
            "possible_denial_reasons": ["Required documentation is absent."], "supporting_strengths": ["Persistent symptoms are documented."],
            "ai_reasoning": ["The retrieved Medical Necessity clause requires conservative treatment."], "next_best_actions": ["Upload therapy notes."],
            "policy_citations": [{"section": "Medical Necessity", "page": 2, "excerpt": "Conservative treatment is required."}, {"section": "Invented", "page": 99, "excerpt": "must be discarded"}],
        }


def insight_service() -> AIInsightService:
    return AIInsightService(ApprovalPredictionRepository(), AuthorizationRepository(), ClinicalAnalysisRepository(), RAGAnalysisRepository(), PromptLoader(Path(__file__).parents[1] / "prompts"), MockAzureOpenAI())  # type: ignore[arg-type]


def seed_inputs(db: Session) -> Document:
    patient = Patient(first_name="Insight", last_name="Patient", dob=date(1980, 1, 1), gender="other", mrn="INSIGHT-100", insurance_provider="Acme")
    db.add(patient); db.flush()
    document = Document(patient_id=patient.id, filename="insight.pdf", original_filename="insight.pdf", file_type="pdf", mime_type="application/pdf", size=1, storage_path="uploads/insight.pdf", status=DocumentStatus.EXTRACTED)
    db.add(document); db.flush()
    analysis = ClinicalAnalysis(document_id=document.id, summary_json={"diagnoses": ["Pain"], "medical_necessity": "Persistent symptoms"}, model="test", processing_time=0.1)
    rag = RAGAnalysis(document_id=document.id, payer="Acme", response_json={"policy_citations": [{"section": "Medical Necessity", "page": 2, "excerpt": "Conservative treatment is required."}]}, retrieved_chunks=[], processing_time=0.1)
    db.add_all([analysis, rag]); db.flush()
    db.add(PriorAuthorizationDraft(patient_id=patient.id, document_id=document.id, analysis_id=analysis.id, rag_analysis_id=rag.id, draft_json={"patient_summary": "Persistent pain"}, version=1, created_by=1)); db.commit()
    return document


def test_ai_insight_api_caches_and_validates_policy_citations(client: TestClient, admin_headers: dict[str, str], db_session: Session) -> None:
    app.dependency_overrides[get_ai_insight_service] = insight_service
    document = seed_inputs(db_session)
    created = client.post(f"/api/v1/ai/predict/{document.id}", headers=admin_headers)
    assert created.status_code == 200
    assert created.json()["prediction_json"]["policy_citations"] == [{"section": "Medical Necessity", "page": 2, "excerpt": "Conservative treatment is required."}]
    cached = client.post(f"/api/v1/ai/predict/{document.id}", headers=admin_headers)
    assert cached.status_code == 200 and cached.json()["id"] == created.json()["id"]
    assert client.get(f"/api/v1/ai/prediction/{document.id}", headers=admin_headers).status_code == 200
    assert client.delete(f"/api/v1/ai/prediction/{document.id}", headers=admin_headers).status_code == 204


def test_ai_insight_prompts_include_all_traceable_inputs() -> None:
    loader = PromptLoader(Path(__file__).parents[1] / "prompts")
    for name in ("approval_prediction.md", "clinical_recommendations.md", "missing_evidence.md"):
        prompt = loader.load(name)
        assert "{{clinical_analysis}}" in prompt and "{{rag_analysis}}" in prompt and "{{prior_auth_draft}}" in prompt and "{{historical_authorization_status}}" in prompt

