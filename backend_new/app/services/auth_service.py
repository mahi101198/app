"""
app/services/auth_service.py
-----------------------------
Business logic for user registration and token verification.
Orchestrates Firebase Auth + Firestore writes.
"""
import asyncio
import logging
import uuid
from datetime import datetime, timezone

import firebase_admin
from firebase_admin import auth as firebase_auth
from fastapi import HTTPException, status

from app.models.enums import UserRole
from app.repositories.user_repository import UserRepository
from app.repositories.tenant_repository import TenantRepository
from app.schemas.auth import RegisterRequest

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(self, user_repo: UserRepository, tenant_repo: TenantRepository):
        self.user_repo = user_repo
        self.tenant_repo = tenant_repo

    async def register_dairy_owner(self, payload: RegisterRequest) -> dict:
        """
        1. Create Firebase user (via thread executor — SDK is sync)
        2. Idempotency check — return early if already registered
        3. Create tenant doc (address/location left empty for onboarding)
        4. Create auth_user doc with dairy_admin role
        """
        # 1. Get or create Firebase user (sync SDK → run in thread)
        try:
            fb_user = await asyncio.to_thread(
                firebase_auth.get_user_by_email, payload.email
            )
            uid = fb_user.uid
        except firebase_admin.auth.UserNotFoundError:
            try:
                fb_user = await asyncio.to_thread(
                    firebase_auth.create_user,
                    email=payload.email,
                    password=payload.password,
                    display_name=payload.name,
                )
                uid = fb_user.uid
            except firebase_admin.auth.EmailAlreadyExistsError:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Email already exists",
                )

        # 2. Idempotency — return early if already registered
        existing = await self.user_repo.get_by_uid(uid)
        if existing:
            return {
                "success": True,
                "uid": uid,
                "tenant_id": existing.get("tenant_id"),
                "message": "User already registered",
            }

        # 3. Create tenant (address fields left empty; filled during onboarding)
        tenant_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        tenant_doc = {
            "tenant_id": tenant_id,
            "dairy_name": payload.dairy_name,
            "owner_name": payload.name,
            "email": payload.email,
            "mobile": payload.mobile or "",
            # Address fields populated during onboarding
            "address": "",
            "city": "",
            "state": "",
            "pin_code": "",
            "status": "inactive",
            "onboarding_completed": False,
            "created_at": now,
            "owner_uid": uid,
        }
        await self.tenant_repo.create(tenant_doc)

        # 4. Create auth_user doc
        auth_user_doc = {
            "uid": uid,
            "email": payload.email,
            "role": UserRole.DAIRY_ADMIN,
            "tenant_id": tenant_id,
            "name": payload.name,
            "mobile": payload.mobile or "",
            "is_active": True,
            "onboarding_completed": False,
            "created_at": now,
        }
        await self.user_repo.create(auth_user_doc)

        logger.info(f"Registered new dairy admin uid={uid} tenant={tenant_id}")

        return {
            "success": True,
            "uid": uid,
            "tenant_id": tenant_id,
            "message": "Dairy owner registered successfully",
        }

    async def verify_token_and_get_user(self, token: str) -> dict:
        """Verify Firebase ID token → return DB user profile."""
        try:
            decoded = await asyncio.to_thread(firebase_auth.verify_id_token, token)
            uid = decoded["uid"]
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=f"Invalid token: {exc}",
            )


        user = await self.user_repo.get_by_uid(uid)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="User not found",
            )
        return user
