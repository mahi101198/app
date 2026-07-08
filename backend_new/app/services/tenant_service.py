"""
app/services/tenant_service.py
--------------------------------
Business logic for tenant profile management.
"""
import logging
from datetime import datetime, timezone
from fastapi import HTTPException, status

from app.repositories.collection_repository import CollectionRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.schemas.tenant import TenantUpdateSchema

logger = logging.getLogger(__name__)


class TenantService:
    def __init__(
        self,
        tenant_repo: TenantRepository,
        user_repo: UserRepository,
        collection_repo: CollectionRepository | None = None,
        audit_repo: AuditRepository | None = None,
    ):
        self.tenant_repo = tenant_repo
        self.user_repo = user_repo
        self.collection_repo = collection_repo
        self.audit_repo = audit_repo

    async def get_profile(self, tenant_id: str) -> dict:
        tenant = await self.tenant_repo.get(tenant_id)
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
            )
        return tenant

    async def update_profile(
        self, tenant_id: str, data: TenantUpdateSchema, changed_by: str
    ) -> dict:
        updates = data.model_dump(exclude_none=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update"
            )
        existing = await self.tenant_repo.get(tenant_id)
        modified = await self.tenant_repo.update(tenant_id, updates)
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tenant not found or no changes made",
            )
        if self.audit_repo:
            await self.audit_repo.log(
                tenant_id=tenant_id,
                table_name="tenant_profile",
                record_id=tenant_id,
                action_type="update",
                changed_by=changed_by,
                old_values=existing or {},
                new_values={**(existing or {}), **updates},
            )
        return {"success": True, "message": "Profile updated successfully"}

    async def update_logo(
        self, tenant_id: str, logo_url: str, changed_by: str
    ) -> dict:
        existing = await self.tenant_repo.get(tenant_id)
        modified = await self.tenant_repo.update(tenant_id, {"logo_url": logo_url})
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
            )
        if self.audit_repo:
            await self.audit_repo.log(
                tenant_id=tenant_id,
                table_name="tenant_profile",
                record_id=tenant_id,
                action_type="update",
                changed_by=changed_by,
                old_values=existing or {},
                new_values={**(existing or {}), "logo_url": logo_url},
            )
        return {"success": True, "logo_url": logo_url}

    async def get_stats(self, tenant_id: str) -> dict:
        total_collectors = await self.user_repo.count_collectors_for_tenant(tenant_id)
        active_collectors = await self.user_repo.count_active_collectors_for_tenant(tenant_id)

        collections_today = 0.0
        if self.collection_repo:
            today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
            today_records = await self.collection_repo.list_for_date(tenant_id, today)
            collections_today = sum(r.get("litres", 0) for r in today_records)

        return {
            "total_collectors": total_collectors,
            "active_collectors": active_collectors,
            "collections_today": round(collections_today, 1),
            "total_customers": 0,  # Managed by Android app via Firestore
        }
