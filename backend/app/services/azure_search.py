from functools import lru_cache

from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.models import VectorizedQuery

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError


class AzureSearchService:
    def __init__(self, settings: Settings, client: SearchClient | None = None) -> None:
        self.settings = settings
        self.client = client

    def _client(self) -> SearchClient:
        if self.client:
            return self.client

        print("\n========== AZURE SEARCH CONFIG ==========")
        print("ENDPOINT :", self.settings.azure_search_endpoint)
        print("API KEY  :", "Loaded" if self.settings.azure_search_api_key else "Missing")
        print("INDEX    :", self.settings.azure_search_index)
        print("=========================================\n")

        if (
            not self.settings.azure_search_endpoint
            or not self.settings.azure_search_api_key
            or not self.settings.azure_search_index
        ):
            raise AppError(503, "Policy retrieval is not configured")

        self.client = SearchClient(
            endpoint=self.settings.azure_search_endpoint,
            index_name=self.settings.azure_search_index,
            credential=AzureKeyCredential(self.settings.azure_search_api_key),
        )

        return self.client

    def upload_chunks(self, chunks: list[dict[str, object]]) -> None:
        results = self._client().upload_documents(documents=chunks)
        if not all(result.succeeded for result in results):
            raise AppError(502, "One or more policy chunks could not be indexed")

    def retrieve(self, embedding: list[float], payer: str, top: int = 5) -> list[dict[str, object]]:
        query = VectorizedQuery(
            vector=embedding,
            k_nearest_neighbors=top,
            fields="embedding",
        )

        safe_payer = payer.replace("'", "''")

        results = self._client().search(
            search_text=None,
            vector_queries=[query],
            filter=f"payer eq '{safe_payer}'",
            top=top,
            select=[
                "id",
                "content",
                "payer",
                "policy_name",
                "page_number",
                "section",
                "effective_date",
                "category",
            ],
        )

        return [
            {**dict(result), "similarity_score": result.get("@search.score", 0.0)}
            for result in results
        ]


@lru_cache
def get_azure_search_service() -> AzureSearchService:
    return AzureSearchService(get_settings())