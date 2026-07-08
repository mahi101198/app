"""
app/services/collector_service.py
-----------------------------------
Business logic for collector creation, toggling and updates.
Coordinates Firebase Auth + MongoDB via repositories.
Also handles email sending via Resend.
"""
import asyncio
import logging
import uuid
from datetime import datetime, timezone

import firebase_admin
import resend
from fastapi import HTTPException, status
from firebase_admin import auth as firebase_auth

from app.core.config import settings
from app.models.enums import UserRole
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.repositories.audit_repository import AuditRepository
from app.schemas.collector import CollectorCreateSchema, CollectorUpdateSchema

logger = logging.getLogger(__name__)

resend.api_key = settings.RESEND_API_KEY


class CollectorService:
    def __init__(
        self,
        user_repo: UserRepository,
        tenant_repo: TenantRepository,
        audit_repo: AuditRepository,
    ):
        self.user_repo = user_repo
        self.tenant_repo = tenant_repo
        self.audit_repo = audit_repo

    async def create_collector(
        self, tenant_id: str, data: CollectorCreateSchema, changed_by: str
    ) -> dict:
        """
        1. Generate temp password
        2. Create Firebase user
        3. Persist to Firestore
        4. Send welcome email with credentials (non-blocking)
        """
        # Simple password format: dairyfirstname@12345
        first_name = data.name.strip().split()[0].lower()
        first_name_clean = "".join(c for c in first_name if c.isalnum())
        if not first_name_clean:
            first_name_clean = "user"
        temp_password = f"dairy{first_name_clean}@12345"

        try:
            fb_user = firebase_auth.create_user(
                email=data.email,
                password=temp_password,
                display_name=data.name,
            )
        except firebase_admin.auth.EmailAlreadyExistsError:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already exists",
            )

        uid = fb_user.uid
        now = datetime.now(timezone.utc).isoformat()

        collector_doc = {
            "uid": uid,
            "email": data.email,
            "role": UserRole.COLLECTOR,
            "tenant_id": tenant_id,
            "name": data.name,
            "mobile": data.mobile,
            "is_active": True,
            "created_at": now,
        }
        await self.user_repo.create(collector_doc)
        await self.audit_repo.log(
            tenant_id=tenant_id,
            table_name="collectors",
            record_id=uid,
            action_type="create",
            changed_by=changed_by,
            new_values=collector_doc,
        )

        # Send welcome email — fire and forget (non-blocking)
        tenant = await self.tenant_repo.get(tenant_id) or {}
        asyncio.create_task(
            self._send_welcome_email(data.email, data.name, temp_password, tenant)
        )

        return {
            "success": True,
            "collector": {
                "uid": uid,
                "name": data.name,
                "email": data.email,
                "mobile": data.mobile,
                "temp_password": temp_password,
            },
            "message": "Collector created successfully. Credentials sent via email.",
        }

    async def toggle_collector(
        self, uid: str, is_active: bool, changed_by: str
    ) -> dict:
        """Activate or deactivate a collector in both Firebase and MongoDB."""
        existing = await self.user_repo.get_by_uid(uid)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collector not found",
            )
        try:
            firebase_auth.update_user(uid, disabled=not is_active)
        except Exception as exc:
            logger.error("Firebase toggle failed for uid=%s: %s", uid, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Firebase update failed: {exc}",
            )

        modified = await self.user_repo.update(uid, {"is_active": is_active})
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collector not found",
            )
        await self.audit_repo.log(
            tenant_id=existing.get("tenant_id", ""),
            table_name="collectors",
            record_id=uid,
            action_type="update",
            changed_by=changed_by,
            old_values=existing,
            new_values={**existing, "is_active": is_active},
        )

        action = "activated" if is_active else "deactivated"
        return {"success": True, "message": f"Collector {action} successfully"}

    async def update_collector(
        self, uid: str, data: CollectorUpdateSchema, changed_by: str
    ) -> dict:
        """Update allowed collector fields."""
        existing = await self.user_repo.get_by_uid(uid)
        if not existing:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collector not found",
            )
        updates = data.model_dump(exclude_none=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No valid fields to update",
            )
        modified = await self.user_repo.update(uid, updates)
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collector not found",
            )
        await self.audit_repo.log(
            tenant_id=existing.get("tenant_id", ""),
            table_name="collectors",
            record_id=uid,
            action_type="update",
            changed_by=changed_by,
            old_values=existing,
            new_values={**existing, **updates},
        )
        return {"success": True, "message": "Collector updated successfully"}

    async def reset_password(self, uid: str, changed_by: str) -> dict:
        """Reset a collector's password."""
        user = await self.user_repo.get_by_uid(uid)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collector not found",
            )
            
        first_name = user.get("name", "User").strip().split()[0].lower()
        first_name_clean = "".join(c for c in first_name if c.isalnum())
        if not first_name_clean:
            first_name_clean = "user"
        new_password = f"dairy{first_name_clean}@12345"

        try:
            firebase_auth.update_user(uid, password=new_password)
        except Exception as exc:
            logger.error("Firebase password update failed for uid=%s: %s", uid, exc)
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Firebase password update failed: {exc}",
            )
        await self.audit_repo.log(
            tenant_id=user.get("tenant_id", ""),
            table_name="collectors",
            record_id=uid,
            action_type="update",
            changed_by=changed_by,
            old_values={"password_reset": False},
            new_values={"password_reset": True},
        )
            
        return {
            "success": True, 
            "temp_password": new_password,
            "message": "Password reset successfully."
        }

    async def list_collectors(self, tenant_id: str) -> dict:
        collectors = await self.user_repo.list_collectors_for_tenant(tenant_id)
        return {"collectors": collectors, "count": len(collectors)}

    async def delete_collector(self, uid: str, changed_by: str) -> dict:
        """Delete a collector from Firebase Auth and Firestore."""
        user = await self.user_repo.get_by_uid(uid)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Collector not found",
            )
        try:
            firebase_auth.delete_user(uid)
        except Exception as exc:
            logger.warning("Firebase Auth delete failed for uid=%s: %s", uid, exc)
        await self.user_repo.col.document(uid).delete()
        await self.audit_repo.log(
            tenant_id=user.get("tenant_id", ""),
            table_name="collectors",
            record_id=uid,
            action_type="delete",
            changed_by=changed_by,
            old_values=user,
        )
        return {"success": True, "message": "Collector deleted successfully"}

    # ── Internal helpers ──────────────────────────────────────────────────────

    async def _send_welcome_email(
        self, email: str, name: str, temp_password: str, tenant: dict
    ) -> None:
        dairy_name = tenant.get("dairy_name", "DairyBook")

        # Generate a Firebase password reset link so the collector can set their own password
        reset_link = None
        try:
            reset_link = await asyncio.to_thread(
                firebase_auth.generate_password_reset_link, email
            )
            logger.info("Password reset link generated for %s", email)
        except Exception as exc:
            logger.warning("Could not generate reset link for %s: %s", email, exc)

        html = f"""
        <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto; background: #f9fafb; padding: 20px; border-radius: 10px;">
            <div style="background: white; padding: 30px; border-radius: 8px; border: 1px solid #e5e7eb;">
                <h2 style="color: #111827; margin-top: 0;">Welcome to {dairy_name}! 🎉</h2>
                <p style="color: #374151;">Hi <strong>{name}</strong>,</p>
                <p style="color: #374151;">You have been added as a milk collector. Here are your temporary login credentials for the <strong>DairyBook app</strong>:</p>
                <div style="background: #f3f4f6; padding: 16px; border-radius: 6px; margin: 20px 0; border-left: 4px solid #10b981;">
                    <p style="margin: 4px 0;"><strong>Email:</strong> {email}</p>
                    <p style="margin: 4px 0;"><strong>Temporary Password:</strong> <code style="background:#e5e7eb;padding:2px 6px;border-radius:4px;">{temp_password}</code></p>
                </div>
                {f'<p style="color:#374151;">Or use this link to set your own password: <a href="{reset_link}" style="color:#10b981;">Set Password</a></p>' if reset_link else ''}
                <p style="color: #374151;">📱 Please download the <strong>DairyBook app</strong> and login with the credentials above.</p>
                <p style="color: #ef4444; font-size: 13px;"><strong>⚠️ Important:</strong> Please change your password after first login for security.</p>
                <hr style="border: none; border-top: 1px solid #e5e7eb; margin: 20px 0;">
                <p style="color: #6b7280; font-size: 12px; margin-bottom: 0;">Best regards,<br><strong>{dairy_name} Team</strong></p>
            </div>
        </div>
        """

        # NOTE: Resend's onboarding@resend.dev sender can ONLY deliver to the Resend
        # account owner's email address. To send to arbitrary recipients you must verify
        # a custom domain at https://resend.com/domains and update SENDER_EMAIL in .env.
        # Until then, credentials are logged below as a fallback.
        if not settings.RESEND_API_KEY or settings.RESEND_API_KEY.strip() == "":
            logger.warning(
                "RESEND_API_KEY not configured. Collector credentials for %s: email=%s, temp_password=%s",
                name, email, temp_password
            )
            return

        try:
            await asyncio.to_thread(
                resend.Emails.send,
                {
                    "from": settings.SENDER_EMAIL,
                    "to": [email],
                    "subject": f"Welcome to {dairy_name} — Your Login Credentials",
                    "html": html,
                },
            )
            logger.info("Welcome email sent successfully to %s", email)
        except Exception as exc:
            # ⚠️ IMPORTANT: Log credentials so admin can share them manually
            # Common cause: onboarding@resend.dev can only send to your Resend account email.
            # Fix: verify a custom domain at https://resend.com/domains
            logger.error(
                "Failed to send welcome email to %s: %s. "
                "FALLBACK CREDENTIALS — email=%s | temp_password=%s | reset_link=%s",
                email, exc, email, temp_password, reset_link or "N/A"
            )
