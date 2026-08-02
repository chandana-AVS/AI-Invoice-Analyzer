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

    # App
    cors_origins: str = "http://localhost:5173,http://localhost:3000"

    # Ollama configuration
    ollama_base_url: str = "http://localhost:11434"
    ollama_embedding_model: str = "nomic-embed-text"  # Fast, accurate embeddings
    ollama_llm_model: str = "llama2"  # LLM for generating search answers

    @property
    def cors_origins_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()
