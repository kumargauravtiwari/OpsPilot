"""Application configuration loaded from environment variables."""

from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Typed runtime settings shared across the application."""

    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_name: str = "OpsPilot"
    app_env: str = "development"
    log_level: str = "INFO"
    api_host: str = "0.0.0.0"
    api_port: int = 8000
    frontend_url: str = ""

    llm_provider: str = "mock"
    openai_api_key: str = ""
    openai_base_url: str = "https://api.openai.com/v1"
    openai_model: str = "gpt-4o-mini"
    local_llm_base_url: str = "http://localhost:11434/v1"
    local_llm_model: str = "llama3.1"

    chroma_persist_directory: str = "./data/chroma"
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    retrieval_confidence_threshold: float = Field(default=0.55, ge=0.0, le=1.0)
    retrieval_k: int = Field(default=4, ge=1, le=20)

    approval_token: str = "change-me-for-local-use"
    approval_required_role: str = "support_approver"
    checkpoint_database: str = "./data/opspilot_checkpoints.sqlite"


@lru_cache
def get_settings() -> Settings:
    """Return a cached settings instance."""

    return Settings()
