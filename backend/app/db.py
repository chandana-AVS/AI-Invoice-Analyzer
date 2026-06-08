"""Supabase client (server-side, uses service_role key).

The service_role key bypasses Row Level Security, so this client must NEVER
be exposed to the browser. It lives only in the FastAPI process.
"""
from functools import lru_cache

from supabase import Client, create_client

from app.config import get_settings


@lru_cache
def get_supabase() -> Client:
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_service_role_key)
