import json
import logging
from time import perf_counter

from sqlalchemy.orm import Session

from app.core.exceptions import AppError, NotFoundError
from app.models import Document, RAGAnalysis
from app.repositories.clinical_analyses import (
    ClinicalAnalysisRepository,
)
from app.repositories.rag import (
    PolicyChunkRepository,
    RAGAnalysisRepository,
)
from app.schemas.rag import RAGResult
from app.services.azure_openai import (
    AzureOpenAIService,
)
from app.services.prompt_service import (
    PolicyPromptService,
)

logger = logging.getLogger(__name__)


class RAGService:
    def __init__(
        self,
        analyses: ClinicalAnalysisRepository,
        results: RAGAnalysisRepository,
        chunks: PolicyChunkRepository,
        prompts: PolicyPromptService,
        gpt: AzureOpenAIService,
    ) -> None:
        self.analyses = analyses
        self.results = results
        self.chunks = chunks
        self.prompts = prompts
        self.gpt = gpt

    def analyze(
        self,
        db: Session,
        document_id: int,
    ) -> RAGAnalysis:

        # ---------------------------------------------------------
        # 1. Get document
        # ---------------------------------------------------------

        document = db.get(
            Document,
            document_id,
        )

        if not document or not document.patient:
            raise NotFoundError(
                "Document not found"
            )

        # ---------------------------------------------------------
        # 2. Get clinical analysis
        # ---------------------------------------------------------

        clinical = (
            self.analyses.get_by_document_id(
                db,
                document_id,
            )
        )

        if not clinical:
            raise AppError(
                409,
                "Clinical analysis must be completed before policy interpretation",
            )

        # ---------------------------------------------------------
        # 3. Patient payer: this is the hard applicability boundary.
        # ---------------------------------------------------------

        payer = (
            document.patient.insurance_provider
            or ""
        ).strip()

        logger.info(
            "POLICY MATCH DEBUG: document_id=%s payer=%r",
            document_id,
            payer,
        )

        # ---------------------------------------------------------
        # 4. Convert clinical analysis to JSON
        # ---------------------------------------------------------

        clinical_json = json.dumps(
            clinical.summary_json,
            ensure_ascii=False,
        )

        # ---------------------------------------------------------
        # 5. Retrieve only the patient's payer policies, then rank those
        # chunks by clinical relevance.
        # ---------------------------------------------------------

        ranked_chunks = (
            self.chunks.retrieve_relevant_for_payer(
                db,
                payer,
                clinical.summary_json,
                limit=8,
            )
        )

        logger.info(
            "POLICY MATCH DEBUG: clinically relevant chunks=%s",
            len(ranked_chunks),
        )

        # ---------------------------------------------------------
        # 6. No clinically relevant policy found
        # ---------------------------------------------------------

        if not ranked_chunks:

            logger.warning(
                "No clinically relevant policy found "
                "for document_id=%s",
                document_id,
            )

            raise AppError(
                404,
                "No matching payer policy found.",
            )

        # ---------------------------------------------------------
        # 7. Prepare policy evidence
        # ---------------------------------------------------------

        retrieved = []

        for chunk, similarity in ranked_chunks:

            policy_payer = (
                chunk.payer or ""
            ).strip()

            payer_matches = payer.casefold() == policy_payer.casefold()

            # Defense in depth: the repository already applies this boundary.
            if not payer_matches:
                logger.error(
                    "Rejected retrieved chunk outside payer boundary: "
                    "document_id=%s patient_payer=%r chunk_payer=%r "
                    "policy=%r",
                    document_id,
                    payer,
                    policy_payer,
                    chunk.policy_name,
                )
                continue

            retrieved.append(
                {
                    "id": chunk.search_key,
                    "content": chunk.content,
                    "payer": policy_payer,
                    "policy_name": chunk.policy_name,
                    "page_number": chunk.page_number,
                    "section": chunk.section,
                    "effective_date": (
                        chunk.effective_date
                    ),
                    "category": chunk.category,
                    "similarity_score": round(
                        similarity,
                        4,
                    ),
                    "payer_match": payer_matches,
                }
            )

        # ---------------------------------------------------------
        # 8. Log policy candidates
        # ---------------------------------------------------------

        for item in retrieved:
            logger.info(
                "POLICY CANDIDATE: policy=%r "
                "payer=%r similarity=%s payer_match=%s page=%s",
                item["policy_name"],
                item["payer"],
                item["similarity_score"],
                item["payer_match"],
                item["page_number"],
            )

        if not retrieved:
            # Defensive guard in case a future repository implementation ever
            # returns a cross-payer chunk. Do not send it to the model.
            raise AppError(404, "No matching payer policy found.")

        # ---------------------------------------------------------
        # 9. Build policy context
        # ---------------------------------------------------------

        context_parts = []

        for item in retrieved:

            context_parts.append(
                (
                    f"[Policy: {item['policy_name']} | "
                    f"payer: {item['payer']} | "
                    "payer_status: MATCH | "
                    f"section: {item['section']} | "
                    f"page: {item['page_number']} | "
                    f"relevance: "
                    f"{item['similarity_score']}]\n"
                    f"{item['content']}"
                )
            )

        context = "\n\n".join(
            context_parts
        )

        # ---------------------------------------------------------
        # 10. Build GPT prompt
        # ---------------------------------------------------------

        system, prompt = (
            self.prompts.build_messages(
                clinical_json,
                context,
            )
        )

        started = perf_counter()

        # ---------------------------------------------------------
        # 11. GPT policy interpretation
        # ---------------------------------------------------------

        raw_result = self.gpt.generate_json(
            system,
            prompt,
        )

        # ---------------------------------------------------------
        # 12. Backward compatibility for typo
        # ---------------------------------------------------------

        if (
            "medical_neccessity_summary"
            in raw_result
        ):
            raw_result[
                "medical_necessity_summary"
            ] = raw_result.pop(
                "medical_neccessity_summary"
            )

        # ---------------------------------------------------------
        # 13. Validate structured result
        # ---------------------------------------------------------

        parsed = RAGResult.model_validate(
            raw_result
        )

        elapsed = (
            perf_counter()
            - started
        )

        # ---------------------------------------------------------
        # 14. Require policy citations
        # ---------------------------------------------------------

        if not parsed.policy_citations:
            raise AppError(
                502,
                "Policy interpretation returned without policy citations",
            )

        # ---------------------------------------------------------
        # 15. Save RAG analysis
        # ---------------------------------------------------------

        existing = (
            self.results.get_by_document_id(
                db,
                document_id,
            )
        )

        values = {
            "payer": payer,
            "response_json": (
                parsed.model_dump()
            ),
            "retrieved_chunks": retrieved,
            "processing_time": elapsed,
        }

        if existing:

            result = self.results.update(
                db,
                existing,
                values,
            )

        else:

            result = self.results.create(
                db,
                {
                    "document_id": document_id,
                    **values,
                },
            )

        db.commit()
        db.refresh(result)

        logger.info(
            "RAG interpretation completed "
            "for document_id=%s with %s "
            "relevant policy chunks",
            document_id,
            len(retrieved),
        )

        return result


def get_rag_service() -> RAGService:

    from app.repositories.clinical_analyses import (
        ClinicalAnalysisRepository,
    )

    from app.repositories.rag import (
        PolicyChunkRepository,
        RAGAnalysisRepository,
    )

    from app.services.prompt_manager import (
        PromptLoader,
    )

    from app.services.prompt_service import (
        PolicyPromptService,
    )

    from app.services.azure_openai import (
        get_azure_openai_service,
    )

    from app.core.config import (
        get_settings,
    )

    settings = get_settings()

    prompts = PolicyPromptService(
        PromptLoader(
            settings.prompts_dir
        )
    )

    return RAGService(
        ClinicalAnalysisRepository(),
        RAGAnalysisRepository(),
        PolicyChunkRepository(),
        prompts,
        get_azure_openai_service(),
    )
