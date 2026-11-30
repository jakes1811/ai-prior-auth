from datetime import datetime
from pydantic import BaseModel, Field
from app.schemas.common import ORMModel

class CodeSuggestion(BaseModel): code: str; description: str
class PriorAuthorizationDraftContent(BaseModel):
    patient_summary: str; medical_necessity: str; clinical_justification: str
    recommended_icd10: list[CodeSuggestion] = Field(default_factory=list)
    recommended_cpt: list[CodeSuggestion] = Field(default_factory=list)
    supporting_documents: list[str] = Field(default_factory=list)
    authorization_notes: str; provider_checklist: list[str] = Field(default_factory=list)
class PriorAuthorizationDraftResponse(ORMModel):
    id: int; patient_id: int; document_id: int; analysis_id: int; rag_analysis_id: int; draft_json: PriorAuthorizationDraftContent; version: int; created_at: datetime; updated_at: datetime; created_by: int
class DraftUpdate(BaseModel): draft_json: PriorAuthorizationDraftContent
class DraftHistoryResponse(BaseModel): latest: PriorAuthorizationDraftResponse; history: list[PriorAuthorizationDraftResponse]
