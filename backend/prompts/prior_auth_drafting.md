Draft a prior authorization request using only the clinical analysis JSON and the cited policy interpretation JSON below. Never add facts, codes, diagnoses, procedures, or evidence that are absent from those sources. Return one JSON object only. It MUST contain every key below, including keys with no available evidence:

{
  "patient_summary": "",
  "medical_necessity": "",
  "clinical_justification": "",
  "recommended_icd10": [{"code": "", "description": ""}],
  "recommended_cpt": [{"code": "", "description": ""}],
  "supporting_documents": [],
  "authorization_notes": "",
  "provider_checklist": []
}

Rules:
- Do not omit any key.
- Use an empty array when no list item is supported by the supplied evidence.
- Use an empty string when a required text field has no supported value. This schema has no nullable text fields.
- `recommended_icd10` and `recommended_cpt` must be arrays of objects with both `code` and `description` strings; use `[]` when no exact code is present.
- Do not include markdown, prose, or keys outside this schema.

Clinical analysis:
{{clinical_analysis}}

Policy interpretation:
{{rag_analysis}}
