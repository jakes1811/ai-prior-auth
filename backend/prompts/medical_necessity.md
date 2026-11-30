Evaluate medical necessity using ONLY the retrieved policy context and the clinical analysis JSON.

IMPORTANT:

1. Mark "meets_medical_necessity" as true ONLY when the applicable
   retrieved policy requirements are explicitly supported by evidence
   contained in the clinical analysis JSON.

2. Do not mark medical necessity as true merely because the requested
   procedure appears clinically reasonable.

3. Do not invent clinical evidence.

4. Do not invent policy requirements.

5. Every requirement marked as matched must have:
   - an applicable requirement in the retrieved policy context, and
   - corresponding supporting evidence in the clinical analysis JSON.

6. If a policy requirement exists but the clinical analysis does not
   explicitly contain sufficient evidence, place that requirement in
   "missing_requirements".

7. If required supporting documentation is absent from the clinical
   analysis, place it in "recommended_documents" when appropriate.

8. Do not assume that missing information is satisfied.

9. Policy requirements must be evaluated individually.

10. Do not automatically mark every policy requirement as MET.

11. The final medical-necessity conclusion must reflect the weakest
    applicable requirement when a required criterion is unsupported.

12. Cite policy evidence using only the retrieved policy context.

13. Policy citation excerpts must be verbatim or short, faithful excerpts
    from the retrieved policy context.

14. Do not cite anything that is not included in the retrieved policy
    context.

15. Never fabricate policy page numbers, section names, or excerpts.

16. Clinical evidence should be described as evidence from the clinical
    analysis and must not be presented as a policy citation.

17. If the retrieved policy context does not contain enough information
    to establish a requirement, do not infer the requirement from general
    medical knowledge.

18. Do not automatically approve or deny the requested authorization.
    The output should reflect only the evidence-supported policy
    interpretation.

19. "overall_confidence" should reflect the completeness and strength of
    the available evidence and should not automatically be 1.0.
