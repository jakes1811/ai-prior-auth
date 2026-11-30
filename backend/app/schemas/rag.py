from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel


class PolicyCitation(BaseModel):
    section: str
    page: int
    excerpt: str


class RAGResult(BaseModel):
    payer: str
    policy_name: str
    meets_medical_necessity: bool
    overall_confidence: float = Field(ge=0, le=1)

    matched_requirements: list[str]
    missing_requirements: list[str]
    recommended_documents: list[str]

    medical_necessity_summary: str
    policy_citations: list[PolicyCitation]


class RAGAnalysisResponse(ORMModel):
    id: int
    document_id: int
    payer: str
    response_json: RAGResult
    retrieved_chunks: list[dict[str, object]]
    processing_time: float
    created_at: datetime
