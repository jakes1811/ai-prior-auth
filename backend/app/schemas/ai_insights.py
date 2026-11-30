from datetime import datetime

from pydantic import BaseModel, Field

from app.schemas.common import ORMModel
from app.schemas.rag import PolicyCitation


class AIInsightResult(BaseModel):
    approval_probability: float = Field(ge=0, le=1)
    confidence: str = Field(pattern="^(Low|Medium|High)$")
    risk_level: str = Field(pattern="^(Low|Medium|High)$")
    approval_summary: str
    missing_documents: list[str] = Field(default_factory=list)
    recommended_documents: list[str] = Field(default_factory=list)
    missing_clinical_information: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)
    policy_gaps: list[str] = Field(default_factory=list)
    possible_denial_reasons: list[str] = Field(default_factory=list)
    supporting_strengths: list[str] = Field(default_factory=list)
    ai_reasoning: list[str] = Field(default_factory=list)
    next_best_actions: list[str] = Field(default_factory=list)
    policy_citations: list[PolicyCitation] = Field(default_factory=list)


class ApprovalPredictionResponse(ORMModel):
    id: int
    patient_id: int
    document_id: int
    draft_id: int
    prediction_json: AIInsightResult
    approval_probability: float
    confidence: str
    risk_level: str
    created_at: datetime
    created_by: int
