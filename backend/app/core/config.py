from functools import lru_cache
from pathlib import Path

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "AI Prior Authorization Automation Assistant"
    app_version: str = "0.1.0"
    environment: str = "development"
    api_v1_prefix: str = "/api/v1"
    database_url: str = "postgresql+psycopg://prior_auth:change-me-for-production@localhost:5432/prior_auth"
    cors_origins: list[str] = ["http://localhost:5173"]
    log_level: str = "INFO"
    secret_key: str = "development-only-secret-change-before-deployment"
    access_token_expire_minutes: int = 15
    refresh_token_expire_days: int = 7
    storage_dir: Path = Path("storage")
    max_upload_size_bytes: int = 20 * 1024 * 1024
    prompts_dir: Path = Path("prompts")
    azure_openai_endpoint: str | None = None
    azure_openai_api_key: str | None = None
    azure_openai_deployment: str | None = None
    azure_openai_api_version: str = "2024-10-21"
    azure_openai_max_retries: int = 3
    azure_openai_embedding_deployment: str | None = None
    azure_search_endpoint: str | None = None
    azure_search_api_key: str | None = None
    azure_search_index: str | None = None
    policy_storage_dir: Path = Path("storage/policies")

    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore", enable_decoding=False
    )

    @field_validator("cors_origins", mode="before")
    @classmethod
    def parse_cors_origins(cls, value: str | list[str]) -> list[str]:
        if isinstance(value, str):
            return [origin.strip() for origin in value.split(",") if origin.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
