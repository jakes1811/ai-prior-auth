from pathlib import Path

from app.services.prompt_manager import PromptLoader


def test_prior_auth_prompt_references_only_supplied_inputs() -> None:
    loader = PromptLoader(Path(__file__).parents[1] / "prompts")
    template = loader.load("prior_auth_drafting.md")
    coding = loader.load("coding_guidelines.md")
    assert "{{clinical_analysis}}" in template and "{{rag_analysis}}" in template
    assert "Do not infer codes" in coding
