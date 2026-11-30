from functools import lru_cache

from openai import AzureOpenAI

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError


class AzureEmbeddingsService:
    def __init__(self, settings: Settings, client: AzureOpenAI | None = None) -> None:
        self.settings = settings
        self.client = client

    def embed(self, text: str) -> list[float]:
        if not self.settings.azure_openai_embedding_deployment or not self.settings.azure_openai_endpoint or not self.settings.azure_openai_api_key:
            raise AppError(503, "Policy retrieval is not configured")
        if self.client is None:
            self.client = AzureOpenAI(azure_endpoint=self.settings.azure_openai_endpoint, api_key=self.settings.azure_openai_api_key, api_version=self.settings.azure_openai_api_version)
        return self.client.embeddings.create(model=self.settings.azure_openai_embedding_deployment, input=text).data[0].embedding


@lru_cache
def get_embeddings_service() -> AzureEmbeddingsService:
    return AzureEmbeddingsService(get_settings())
