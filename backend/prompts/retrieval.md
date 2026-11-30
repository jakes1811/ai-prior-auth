Retrieved policy context is authoritative for policy requirements.

The retrieved policy context contains the only policy evidence that may be
used for policy interpretation.

IMPORTANT RETRIEVAL RULES:

1. Payer is a hard applicability boundary. The retrieved context contains
   only policies belonging to the patient's existing payer.

2. Within that payer boundary, clinical relevance determines which policy is
   selected. Do not substitute, infer, or apply another payer's policy.

3. Policy relevance should primarily consider:
   - requested procedure
   - primary diagnosis
   - chief complaint
   - symptoms
   - clinical indication
   - relevant prior diagnostic testing
   - medical-necessity context

4. Ignore unrelated clinical information when determining policy relevance.

5. Every policy requirement must be directly supported by the retrieved
    policy context.

6. Every clinical requirement must be directly supported by the clinical
    analysis.

7. If the policy context does not support a conclusion, do not claim that
    conclusion is supported.

8. If the clinical analysis does not contain evidence required by the policy,
    place the requirement in missing_requirements.

9. If the policy requires documentation that is absent from the clinical
    record, place the document in recommended_documents when appropriate.

10. Do not infer missing clinical evidence.

11. Do not invent policy requirements.

12. Do not use outside medical-policy knowledge.

13. Do not use general medical knowledge to replace missing policy text.

14. Every policy-based conclusion must be traceable to one or more policy
    citations.

15. Policy citations must use only the policy section, page number, and text
    contained in the retrieved context.

16. Do not fabricate page numbers, section names, or excerpts.

17. If several retrieved chunks are from the same policy, treat them as
    evidence from the same policy rather than separate policies.


Retrieved policy context:
{{policy_context}}


Clinical analysis JSON:
{{clinical_json}}
