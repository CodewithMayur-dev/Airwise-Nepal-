"""Typed application settings.

Every knob is environment driven so the same code runs in a sandbox, a laptop
or a container without edits. Unknown provider credentials stay empty: the
backend must keep working (and say why) when a source is unavailable.
"""

from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

Env = Literal["development", "test", "production"]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- application ---
    env: Env = "development"
    log_level: str = "INFO"
    api_prefix: str = "/api/v1"
    cors_origins: str = "http://localhost:3000,http://localhost:8501"
    app_name: str = "AIRWISE Nepal API"

    # --- persistence ---
    database_url: str = "sqlite:///./airwise.db"
    sql_echo: bool = False

    # --- source adapters ---
    openaq_api_key: str = ""
    openaq_base_url: str = "https://api.openaq.org/v3"
    open_meteo_base_url: str = "https://air-quality-api.open-meteo.com/v1/air-quality"
    fetch_timeout_seconds: float = 15.0
    max_retries: int = 2

    # --- data retention ---
    snapshot_max_hours: int = 336  # bounded local snapshots (14 days)
    stale_after_hours: float = 8.0  # a reading older than this is flagged stale

    # --- deferred scope ---
    enable_anomaly: bool = False

    @field_validator("cors_origins")
    @classmethod
    def _split_origins(cls, value: str) -> str:
        return ",".join(part.strip() for part in value.split(",") if part.strip())

    @property
    def cors_origin_list(self) -> list[str]:
        return [part for part in self.cors_origins.split(",") if part]

    @property
    def sqlalchemy_connect_args(self) -> dict:
        # Only SQLite needs the check_same_thread tweak under uvicorn workers.
        if self.database_url.startswith("sqlite"):
            return {"check_same_thread": False}
        return {}

    @property
    def openaq_enabled(self) -> bool:
        return bool(self.openaq_api_key.strip())


@lru_cache
def get_settings() -> Settings:
    return Settings()
