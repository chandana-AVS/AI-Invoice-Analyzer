"""Supabase Storage helpers for raw invoice files."""
import hashlib

from app.config import get_settings
from app.db import get_supabase

settings = get_settings()


def file_hash(data: bytes) -> str:
    """SHA-256 of the raw bytes — used to detect exact re-uploads."""
    return hashlib.sha256(data).hexdigest()


def upload_file(user_id: str, filename: str, data: bytes, content_type: str) -> str:
    """Upload to the invoices bucket under the user's folder. Returns the path."""
    # Prefix with the content hash to avoid name collisions / overwrites.
    path = f"{user_id}/{file_hash(data)[:12]}_{filename}"
    get_supabase().storage.from_(settings.supabase_storage_bucket).upload(
        path,
        data,
        {"content-type": content_type, "upsert": "true"},
    )
    return path
