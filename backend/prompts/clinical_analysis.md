Extract structured clinical information from the following document.

Use this exact JSON shape:
{
  "patient_summary": null,
  "chief_complaint": null,
  "diagnoses": [],
  "symptoms": [],
  "medications": [],
  "procedures": [],
  "allergies": [],
  "lab_results": [],
  "imaging": [],
  "treatment_history": [],
  "medical_necessity": null,
  "missing_documentation": [],
  "confidence": 0.0
}

Rules:
- Only extract information explicitly present in the source text.
- Procedures may include CPT-related procedures only when stated or clearly named in the source text; do not assign or infer a CPT code.
- `missing_documentation` must name only documentation clearly absent relative to an explicitly described clinical plan or procedure. Otherwise use an empty array.
- `confidence` is a number between 0 and 1 reflecting confidence in the extraction from this source document alone.
- Use null rather than an empty string for missing scalar facts.

Clinical document text follows:

{{clinical_text}}
