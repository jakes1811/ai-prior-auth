from pathlib import Path

from app.core.exceptions import AppError


class PromptLoader:
    def __init__(self, prompts_dir: Path) -> None:
        self.prompts_dir = prompts_dir.resolve()

    def load(self, name: str) -> str:
        path = (self.prompts_dir / name).resolve()
        if self.prompts_dir not in path.parents or path.suffix != ".md" or not path.is_file():
            raise AppError(500, "Prompt configuration is unavailable")
        return path.read_text(encoding="utf-8")


class PromptManager:
    def __init__(self, loader: PromptLoader) -> None:
        self.loader = loader

    def clinical_analysis_messages(self, clinical_text: str) -> tuple[str, str]:
        system_prompt = self.loader.load("system_prompt.md")
        template = self.loader.load("clinical_analysis.md")
        if "{{clinical_text}}" not in template:
            raise AppError(500, "Clinical analysis prompt template is invalid")
        return system_prompt, template.replace("{{clinical_text}}", clinical_text)
