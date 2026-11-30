from pathlib import Path

from app.services.prompt_manager import PromptLoader, PromptManager


def test_clinical_prompt_loader_injects_text_without_hardcoded_prompt() -> None:
    prompt_dir = Path(__file__).parents[1] / "prompts"
    manager = PromptManager(PromptLoader(prompt_dir))
    system_prompt, clinical_prompt = manager.clinical_analysis_messages("Patient has no known allergies.")

    assert "Never invent" in system_prompt
    assert "Patient has no known allergies." in clinical_prompt
    assert "{{clinical_text}}" not in clinical_prompt
