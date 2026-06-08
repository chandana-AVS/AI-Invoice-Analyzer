"""Authentication dependency.

The frontend logs in with Supabase (anon key) and sends the resulting JWT as
`Authorization: Bearer <token>`. We verify it server-side and return the user.
"""
from fastapi import Depends, Header, HTTPException, status

from app.db import get_supabase


def get_current_user_id(authorization: str = Header(default="")) -> str:
    """Validate the Supabase JWT and return the user's UUID."""
    if not authorization.lower().startswith("bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or malformed Authorization header",
        )
    token = authorization.split(" ", 1)[1].strip()
    try:
        response = get_supabase().auth.get_user(token)
    except Exception as exc:  # noqa: BLE001 - surface as 401
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        ) from exc

    if not response or not response.user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token"
        )
    return response.user.id


CurrentUser = Depends(get_current_user_id)
