import re

from sqlalchemy import delete, select, func
from sqlalchemy.orm import Session

from app.models import PolicyChunk, RAGAnalysis
from app.repositories.base import Repository


# Words that generally do not help identify a clinical policy.
STOP_WORDS = {
    "the", "and", "with", "from", "that", "this", "have", "has",
    "been", "were", "was", "are", "for", "patient", "document",
    "history", "clinical", "medical", "normal", "none", "not",
    "no", "yes", "age", "year", "years", "old", "male", "female",
    "patient's", "reported", "reports", "including", "also",
    "due", "based", "into", "after", "before", "during",
    "current", "currently", "present", "record", "records",
    "documented", "documentation", "assessment", "evaluation",
    "treatment", "management", "result", "results",
}


# Clinical fields are deliberately weighted differently.
#
# Requested procedures and diagnoses should have the strongest
# influence on policy retrieval.
FIELD_WEIGHTS = {
    "procedures": 0.30,
    "diagnoses": 0.24,
    "chief_complaint": 0.18,
    "medical_necessity": 0.12,
    "symptoms": 0.08,
    "imaging": 0.04,
    "treatment_history": 0.02,
    "medications": 0.01,
    "patient_summary": 0.01,
}


def normalize_text(value: str) -> str:
    """
    Normalize text for comparison.
    """
    return re.sub(
        r"\s+",
        " ",
        str(value).strip().lower(),
    )


def tokenize(text: str) -> set[str]:
    """
    Convert text into meaningful tokens.
    """
    return {
        word
        for word in re.findall(
            r"[a-zA-Z0-9]+",
            text.lower(),
        )
        if len(word) >= 4 and word not in STOP_WORDS
    }


def collect_text_values(value) -> list[str]:
    """
    Recursively extract textual values from dictionaries,
    lists, and scalar values.

    This keeps the retrieval logic generic and independent
    of any particular medical specialty.
    """
    values: list[str] = []

    if isinstance(value, dict):
        for child in value.values():
            values.extend(
                collect_text_values(child)
            )

    elif isinstance(value, list):
        for child in value:
            values.extend(
                collect_text_values(child)
            )

    elif value is not None:
        text = str(value).strip()

        if text:
            values.append(text)

    return values


class PolicyChunkRepository(Repository[PolicyChunk]):
    def __init__(self) -> None:
        super().__init__(PolicyChunk)

    def delete_for_policy(
        self,
        db: Session,
        policy_id: int,
    ) -> None:
        db.execute(
            delete(PolicyChunk).where(
                PolicyChunk.policy_id == policy_id
            )
        )

    def retrieve_for_payer(
        self,
        db: Session,
        payer: str,
        limit: int = 5,
    ) -> list[PolicyChunk]:
        """
        Backward-compatible payer retrieval using the same hard payer
        applicability boundary as the main RAG workflow.
        """

        normalized_payer = normalize_text(payer)

        statement = (
            select(PolicyChunk)
            .where(
                func.lower(
                    func.trim(PolicyChunk.payer)
                ) == normalized_payer
            )
            .order_by(
                PolicyChunk.created_at.desc(),
                PolicyChunk.id.desc(),
            )
            .limit(limit)
        )

        return list(db.scalars(statement))

    def retrieve_relevant_for_payer(
        self,
        db: Session,
        payer: str,
        clinical_data: dict,
        limit: int = 8,
    ) -> list[tuple[PolicyChunk, float]]:
        """
        Retrieve clinically relevant chunks for the patient's payer only.

        Payer is the applicability boundary; clinical relevance ranks the
        policies within that boundary.  A policy from a different payer must
        never be returned as evidence for this authorization.
        """

        normalized_payer = normalize_text(payer)
        if not normalized_payer:
            return []

        statement = select(PolicyChunk).where(
            func.lower(func.trim(PolicyChunk.payer)) == normalized_payer
        )

        chunks = list(
            db.scalars(statement)
        )

        if not chunks:
            return []

        # ---------------------------------------------------------
        # Build weighted clinical search representation.
        # ---------------------------------------------------------

        field_texts: dict[str, str] = {}

        for field, weight in FIELD_WEIGHTS.items():
            value = clinical_data.get(field)

            if value is None:
                continue

            values = collect_text_values(value)

            if not values:
                continue

            field_texts[field] = " ".join(values)

        # ---------------------------------------------------------
        # Fallback if the clinical schema changes.
        # ---------------------------------------------------------

        if not field_texts:
            fallback_values = collect_text_values(
                clinical_data
            )

            if fallback_values:
                field_texts["clinical_data"] = (
                    " ".join(fallback_values)
                )

        # ---------------------------------------------------------
        # Create normalized tokens and phrases per field.
        # ---------------------------------------------------------

        field_tokens: dict[str, set[str]] = {}
        field_phrases: dict[str, list[str]] = {}

        for field, text in field_texts.items():
            normalized = normalize_text(text)

            field_tokens[field] = tokenize(
                normalized
            )

            phrases = []

            for value in collect_text_values(
                clinical_data.get(field)
            ):
                normalized_value = normalize_text(value)

                # Only keep useful multi-word phrases.
                if len(normalized_value.split()) >= 2:
                    phrases.append(
                        normalized_value
                    )

            field_phrases[field] = phrases

        scored: list[
            tuple[PolicyChunk, float]
        ] = []

        for chunk in chunks:

            # Title/category are policy-selection metadata, not evidence.
            # Include them only to rank policies within the payer boundary;
            # the RAG prompt still receives the policy chunk content only.
            content = normalize_text(chunk.content or "")
            selection_text = normalize_text(
                f"{chunk.policy_name or ''} {chunk.category or ''} {content}"
            )

            if not selection_text:
                continue

            policy_tokens = tokenize(selection_text)

            if not policy_tokens:
                continue

            total_clinical_score = 0.0
            matched_field_count = 0

            # -----------------------------------------------------
            # Calculate relevance independently for each field.
            # -----------------------------------------------------

            for field, weight in FIELD_WEIGHTS.items():

                if field not in field_tokens:
                    continue

                clinical_tokens = field_tokens[field]

                if not clinical_tokens:
                    continue

                matched_words = (
                    clinical_tokens.intersection(
                        policy_tokens
                    )
                )

                word_score = (
                    len(matched_words)
                    / max(len(clinical_tokens), 1)
                )

                # -------------------------------------------------
                # Phrase matching is stronger than word matching.
                # -------------------------------------------------

                phrase_matches = 0

                for phrase in field_phrases.get(
                    field,
                    [],
                ):
                    if phrase and phrase in selection_text:
                        phrase_matches += 1

                phrase_count = len(
                    field_phrases.get(
                        field,
                        [],
                    )
                )

                phrase_score = (
                    phrase_matches
                    / max(phrase_count, 1)
                )

                field_score = (
                    (word_score * 0.70)
                    + (phrase_score * 0.30)
                )

                if field_score > 0:
                    matched_field_count += 1

                total_clinical_score += (
                    field_score * weight
                )

            # -----------------------------------------------------
            # Small bonus when multiple clinical fields match.
            # This favors policies that are relevant across
            # procedure + diagnosis + symptoms instead of matching
            # only one generic word.
            # -----------------------------------------------------

            coverage_bonus = min(
                matched_field_count * 0.02,
                0.10,
            )

            final_score = min(
                total_clinical_score
                + coverage_bonus,
                1.0,
            )

            # -----------------------------------------------------
            # Only include clinically relevant policies.
            #
            # Payer-only matches are NOT enough.
            # -----------------------------------------------------

            if total_clinical_score > 0:
                scored.append(
                    (
                        chunk,
                        final_score,
                    )
                )

        # ---------------------------------------------------------
        # Highest relevance first.
        # ---------------------------------------------------------

        scored.sort(
            key=lambda item: (
                item[1],
                item[0].page_number or 0,
                item[0].id,
            ),
            reverse=True,
        )

        return scored[:limit]


class RAGAnalysisRepository(
    Repository[RAGAnalysis]
):
    def __init__(self) -> None:
        super().__init__(RAGAnalysis)

    def get_by_document_id(
        self,
        db: Session,
        document_id: int,
    ) -> RAGAnalysis | None:
        return db.scalar(
            select(RAGAnalysis).where(
                RAGAnalysis.document_id
                == document_id
            )
        )
