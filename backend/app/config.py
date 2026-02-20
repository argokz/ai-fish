from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
    )

    app_name: str = "AI Fishing Assistant API"
    app_host: str = "0.0.0.0"
    app_port: int = 8010
    app_debug: bool = False

    database_url: str = (
        "postgresql://postgres:Danil228@localhost:5440/fish_ai"
    )

    weather_api_base: str = "https://api.open-meteo.com/v1/forecast"
    weather_retries: int = 2
    http_timeout_seconds: float = 10.0

    analysis_provider: Literal["rules", "gemini", "openai"] = "rules"
    gemini_api_key: str | None = None
    gemini_model: str = "gemini-1.5-flash"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    llm_retries: int = 1

    cache_ttl_hours: int = 6
    location_grid_size_deg: float = 0.05
    max_parallel_analysis: int = 6
    sync_workers: int = 2
    sync_queue_size: int = 100
    sync_target_parallelism: int = 4

    cors_origins: list[str] = Field(default_factory=lambda: ["*"])

    @field_validator("cors_origins", mode="before")
    @classmethod
    def _parse_cors_origins(cls, value: object) -> object:
        if isinstance(value, str):
            return [item.strip() for item in value.split(",") if item.strip()]
        return value


@lru_cache
def get_settings() -> Settings:
    return Settings()
