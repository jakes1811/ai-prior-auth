from app.core.exceptions import AppError
from app.services.prompt_manager import PromptLoader


class PolicyPromptService:
    def __init__(self, loader: PromptLoader) -> None:
        self.loader = loader

    def build_messages(self, clinical_json: str, retrieved_policy_context: str) -> tuple[str, str]:
        system = self.loader.load("system.md")
        retrieval = self.loader.load("retrieval.md")
        matching = self.loader.load("policy_matching.md")
        necessity = self.loader.load("medical_necessity.md")
        template = "\n\n".join([retrieval, matching, necessity])
        if "{{clinical_json}}" not in template or "{{policy_context}}" not in template:
            raise AppError(500, "RAG prompt template is invalid")
        return system, template.replace("{{clinical_json}}", clinical_json).replace("{{policy_context}}", retrieved_policy_context)
