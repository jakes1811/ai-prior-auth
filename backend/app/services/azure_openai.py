import json
import logging
import time
from functools import lru_cache

from openai import APIConnectionError, APIStatusError, APITimeoutError, AzureOpenAI, InternalServerError, RateLimitError

from app.core.config import Settings, get_settings
from app.core.exceptions import AppError

logger = logging.getLogger(__name__)


class AzureOpenAIService:
    def __init__(self, settings: Settings, client: AzureOpenAI | None = None) -> None:
        self.settings = settings
        self._client = client

    @property
    def deployment(self) -> str:
        if not self.settings.azure_openai_deployment:
            raise AppError(503, "Clinical analysis is not configured")
        return self.settings.azure_openai_deployment

    def _get_client(self) -> AzureOpenAI:
        if self._client:
            return self._client
        if not self.settings.azure_openai_endpoint or not self.settings.azure_openai_api_key:
            raise AppError(503, "Clinical analysis is not configured")
        self._client = AzureOpenAI(azure_endpoint=self.settings.azure_openai_endpoint, api_key=self.settings.azure_openai_api_key, api_version=self.settings.azure_openai_api_version, max_retries=0)
        return self._client

    def generate_json(self, system_prompt: str, user_prompt: str) -> dict[str, object]:
        last_error: Exception | None = None
        for attempt in range(self.settings.azure_openai_max_retries + 1):
            try:
                response = self._get_client().chat.completions.create(
                    model=self.deployment,
                    messages=[{"role": "system", "content": system_prompt}, {"role": "user", "content": user_prompt}],
                    response_format={"type": "json_object"},
                    temperature=0,
                )
                content = response.choices[0].message.content
                print("=" * 80)
                print("RAW GPT RESPONSE")
                print(content)
                print("=" * 80)
                if not content:
                    raise AppError(502, "Clinical analysis returned an empty response")
                parsed = json.loads(content)
                if not isinstance(parsed, dict):
                    raise AppError(502, "Clinical analysis returned invalid JSON")
                return parsed
            except AppError:
                raise
            except (RateLimitError, APITimeoutError, APIConnectionError, InternalServerError) as exc:
                last_error = exc
            except APIStatusError as exc:
                if exc.status_code not in {429, 500, 502, 503, 504}:
                    logger.warning("Azure OpenAI request failed with status %s", exc.status_code)
                    raise AppError(502, "Clinical analysis provider rejected the request") from exc
                last_error = exc
            except (json.JSONDecodeError, KeyError, TypeError) as exc:
                logger.warning("Azure OpenAI returned unusable structured output")
                raise AppError(502, "Clinical analysis returned invalid structured data") from exc
            if attempt < self.settings.azure_openai_max_retries:
                time.sleep(min(2**attempt, 8))
        logger.error("Azure OpenAI request failed after retries: %s", type(last_error).__name__ if last_error else "unknown")
        raise AppError(503, "Clinical analysis is temporarily unavailable")


@lru_cache
def get_azure_openai_service() -> AzureOpenAIService:
    return AzureOpenAIService(get_settings())
