from functools import lru_cache
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application configuration loaded from environment variables."""

    app_name: str = "YUKTICORE"
    app_tagline: str = "Think Smarter. Code Better."
    app_version: str = "0.1.0"
    yukticore_env: str = "development"
    yukticore_api_host: str = "0.0.0.0"
    yukticore_api_port: int = 8000
    yukticore_cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"

    database_url: str = "sqlite+aiosqlite:///./yukticore.db"
    redis_url: str = "redis://localhost:6379/0"

    llm_provider: str = "none"
    llm_api_key: str = ""
    llm_model: str = "llama-3.3-70b-versatile"
    groq_api_key: str = ""
    gemini_api_key: str = ""
    llm_timeout_seconds: int = 30
    llm_max_retries: int = 2

    sandbox_timeout_seconds: int = 5
    sandbox_max_memory_mb: int = 256
    sandbox_allow_docker: bool = False
    max_code_bytes: int = 100_000

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.yukticore_cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
