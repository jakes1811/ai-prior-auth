from datetime import datetime

from pydantic import BaseModel, Field, AliasChoices, model_validator

from app.schemas.common import ORMModel


class Diagnosis(BaseModel):
    name: str
    status: str | None = None
    icd10: str | None = None


class Medication(BaseModel):
    name: str
    dose: str | None = None
    route: str | None = None
    frequency: str | None = None
    indication: str | None = None


class Procedure(BaseModel):
    name: str
    date: str | None = None
    outcome: str | None = None


class Allergy(BaseModel):
    # Accept either:
    # "agent": "Aspirin"
    # OR
    # "allergy": "Aspirin"
    agent: str = Field(
        validation_alias=AliasChoices("agent", "allergy")
    )

    # GPT may provide "reaction", but your current output doesn't.
    reaction: str | None = None

    severity: str | None = None

    # Accept the GPT "type" field as documentation if present.
    documentation: str | None = Field(
        default=None,
        validation_alias=AliasChoices("documentation", "type")
    )


class LabResult(BaseModel):
    # Accept either:
    # "test": "LDL-C"
    # OR
    # "name": "LDL-C"
    test: str = Field(
        validation_alias=AliasChoices("test", "name")
    )

    # Accept either:
    # "result": "136 mg/dL"
    # OR
    # "value": "136 mg/dL"
    result: str | None = Field(
        default=None,
        validation_alias=AliasChoices("result", "value")
    )

    reference_range: str | None = None
    interpretation: str | None = None


class ImagingStudy(BaseModel):
    # Accept either:
    # "type": "ECG"
    # OR
    # "name": "Resting ECG"
    type: str = Field(
        validation_alias=AliasChoices("type", "name")
    )

    date: str | None = None

    # Accept either:
    # "findings": "..."
    # OR
    # "result": "..."
    findings: str | None = Field(
        default=None,
        validation_alias=AliasChoices("findings", "result")
    )


class TreatmentHistory(BaseModel):
    dates: str | None = None
    treatment: str
    response: str | None = None

    @model_validator(mode="before")
    @classmethod
    def normalize_treatment_history(cls, value):
        # GPT sometimes returns:
        #
        # "Primary-care evaluation for exertional chest pressure"
        #
        # instead of:
        #
        # {
        #     "treatment": "Primary-care evaluation for exertional chest pressure"
        # }
        #
        if isinstance(value, str):
            return {
                "treatment": value
            }

        return value


class ClinicalAnalysisResult(BaseModel):
    patient_summary: str | None = None
    chief_complaint: str | None = None

    diagnoses: list[Diagnosis] = Field(default_factory=list)
    symptoms: list[str] = Field(default_factory=list)
    medications: list[Medication] = Field(default_factory=list)
    procedures: list[Procedure] = Field(default_factory=list)
    allergies: list[Allergy] = Field(default_factory=list)
    lab_results: list[LabResult] = Field(default_factory=list)
    imaging: list[ImagingStudy] = Field(default_factory=list)
    treatment_history: list[TreatmentHistory] = Field(default_factory=list)

    medical_necessity: str | None = None
    missing_documentation: list[str] = Field(default_factory=list)

    confidence: float = Field(ge=0, le=1)


class ClinicalAnalysisResponse(ORMModel):
    id: int
    document_id: int
    summary_json: ClinicalAnalysisResult
    model: str
    created_at: datetime
    processing_time: float