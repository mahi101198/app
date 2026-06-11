"""
app/core/security.py
--------------------
Firebase token verification and role-based FastAPI dependencies.
Uses Firestore (via get_db) to look up user profiles after token verification.
"""
import asyncio
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from firebase_admin import auth as firebase_auth
from google.cloud import firestore
from typing import Optional

from app.db.database import get_db
from app.repositories.user_repository import UserRepository

security = HTTPBearer(auto_error=False)


async def _verify_token(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> dict:
    """Decode Firebase ID token → return raw decoded payload."""
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token",
        )
    try:
        return await asyncio.to_thread(firebase_auth.verify_id_token, credentials.credentials)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"Invalid token: {exc}",
        )



async def get_current_user(
    decoded: dict = Depends(_verify_token),
    db: firestore.AsyncClient = Depends(get_db),
) -> dict:
    """Return the full user profile from Firestore after token verification."""
    uid = decoded["uid"]
    repo = UserRepository(db)
    user = await repo.get_by_uid(uid)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found in database",
        )
    if not user.get("is_active", True):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    return user


async def require_super_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Super admin access required",
        )
    return user


async def require_dairy_admin(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") not in ("dairy_admin", "super_admin"):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Dairy admin access required",
        )
    return user


def tenant_guard(tenant_id: str, user: dict) -> None:
    """Raise 403 if the user doesn't own (or isn't super_admin for) the tenant."""
    if user.get("role") == "super_admin":
        return
    if user.get("tenant_id") != tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Access denied to this tenant",
        )
