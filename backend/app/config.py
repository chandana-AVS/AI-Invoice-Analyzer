"""Centralized configuration loaded from environment / .env file.

A single shared .env lives at the project root (one level above backend/).
We resolve it by absolute path so it's found regardless of the working dir.
"""
from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

# backend/app/config.py -> parents[2] == project root
_ROOT_ENV = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=str(_ROOT_ENV), extra="ignore")

    # Supabase
    supabase_url: str
    supabase_service_role_key: str
    supabase_storage_bucket: str = "invoices"

    # Anthropic Claude
    anthropic_api_key: str
    # Default to the most capable model. Override with ANTHROPIC_MODEL in .env;
    # e.g. claude-haiku-4-5 is much cheaper for high-volume extraction.
    anthropic_model: str = "claude-opus-4-8"

    # App
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # External binaries (Windows convenience)
    tesseract_cmd: str = ""
    poppler_path: str = ""

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
