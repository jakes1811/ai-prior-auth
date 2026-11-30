from app.schemas.rag import RAGResult
from app.services.prompt_service import PolicyPromptService
from app.services.prompt_manager import PromptLoader
from app.models import PolicyChunk
from app.repositories.rag import PolicyChunkRepository
from pathlib import Path
from sqlalchemy.orm import Session


def test_policy_prompt_contains_retrieved_evidence_and_requires_citations() -> None:
    prompts = PolicyPromptService(PromptLoader(Path(__file__).parents[1] / "prompts"))
    system, prompt = prompts.build_messages('{"diagnoses":["knee pain"]}', "[Policy: MRI | section: Medical Necessity | page: 4] six weeks therapy")
    assert "evidence-bound" in system
    assert "six weeks therapy" in prompt
    assert "{{policy_context}}" not in prompt


def test_rag_result_requires_policy_citation() -> None:
    result = RAGResult.model_validate({"payer":"Blue Shield","policy_name":"MRI Prior Authorization","meets_medical_necessity":False,"overall_confidence":0.8,"matched_requirements":[],"missing_requirements":["Six weeks therapy"],"recommended_documents":["Progress notes"],"medical_necessity_summary":"Requirement not present.","policy_citations":[{"section":"Medical Necessity","page":4,"excerpt":"Six weeks therapy"}]})
    assert result.policy_citations[0].page == 4


def _chunk(search_key: str, payer: str, name: str, content: str, category: str = "Cardiology") -> PolicyChunk:
    return PolicyChunk(
        search_key=search_key,
        payer=payer,
        policy_name=name,
        content=content,
        page_number=1,
        section="Medical Necessity",
        category=category,
    )


def test_policy_selection_is_hard_filtered_to_patient_payer_and_ranks_within_it(db_session: Session) -> None:
    db_session.add_all([
        _chunk("blue-ccta", "Blue Harbor", "Coronary CT Angiography (CCTA)", "Coverage includes coronary CT angiography for exertional chest discomfort after non-diagnostic exercise testing."),
        _chunk("blue-mri", "Blue Harbor", "MRI Prior Authorization", "Coverage requires musculoskeletal imaging after conservative treatment.", "Imaging"),
        _chunk("univera-ccta", "Univera Healthcare", "Coronary CT Angiography (CCTA)", "Coverage includes coronary CT angiography for exertional chest discomfort after non-diagnostic exercise testing."),
    ])
    db_session.commit()

    clinical = {
        "procedures": [{"name": "Coronary CT angiography (CCTA) with contrast"}],
        "chief_complaint": "Persistent exertional chest discomfort",
        "symptoms": ["shortness of breath with exertion"],
        "medical_necessity": "Exercise treadmill testing was non-diagnostic.",
    }
    selected = PolicyChunkRepository().retrieve_relevant_for_payer(db_session, "  blue harbor  ", clinical)

    assert selected
    assert selected[0][0].policy_name == "Coronary CT Angiography (CCTA)"
    assert {chunk.payer for chunk, _ in selected} == {"Blue Harbor"}


def test_policy_selection_never_substitutes_a_different_payer(db_session: Session) -> None:
    db_session.add(_chunk("univera-only", "Univera Healthcare", "Coronary CT Angiography (CCTA)", "Coverage includes coronary CT angiography."))
    db_session.commit()

    selected = PolicyChunkRepository().retrieve_relevant_for_payer(
        db_session,
        "Blue Harbor",
        {"procedures": ["Coronary CT angiography (CCTA)"]},
    )

    assert selected == []
