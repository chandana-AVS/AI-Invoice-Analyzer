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

    # LLM provider selector: "azure" (Azure OpenAI) or "gemini" (Google Gemini).
    llm_provider: str = "azure"

    # Azure OpenAI (only needed when llm_provider == "azure")
    azure_openai_endpoint: str = ""     # https://<resource>.openai.azure.com/
    azure_openai_api_key: str = ""
    # The *deployment name* you created in Azure (not the base model name).
    # Must be a vision-capable model (e.g. a gpt-4o / gpt-4o-mini deployment)
    # for scanned PDFs and images to work.
    azure_openai_deployment: str = "gpt-4o"
    azure_openai_api_version: str = "2024-10-21"

    # Google Gemini (only needed when llm_provider == "gemini").
    # Driven through Gemini's OpenAI-compatible endpoint, so the same chat /
    # tool-call / vision code path works. Model must be vision-capable.
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"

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
