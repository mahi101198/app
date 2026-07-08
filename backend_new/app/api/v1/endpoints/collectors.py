"""
app/api/v1/endpoints/collectors.py
------------------------------------
Collector management endpoints.
Implements: create, list, toggle (activate/deactivate), update.
"""
from fastapi import APIRouter, Depends

from app.core.security import require_dairy_admin, tenant_guard
from app.db.database import get_db
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.repositories.audit_repository import AuditRepository
from app.schemas.collector import (
    CollectorCreateSchema,
    CollectorToggleSchema,
    CollectorUpdateSchema,
)
from app.services.collector_service import CollectorService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> CollectorService:
    return CollectorService(
        UserRepository(db),
        TenantRepository(db),
        AuditRepository(db),
    )


@router.post("/create", summary="Create a new collector")
async def create_collector(
    tenant_id: str,
    data: CollectorCreateSchema,
    user: dict = Depends(require_dairy_admin),
    service: CollectorService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.create_collector(
        tenant_id, data, user.get("uid", "admin")
    )


@router.get("/list/{tenant_id}", summary="List all collectors for a tenant")
async def list_collectors(
    tenant_id: str,
    user: dict = Depends(require_dairy_admin),
    service: CollectorService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.list_collectors(tenant_id)


@router.put("/{uid}/toggle", summary="Activate or deactivate a collector")
async def toggle_collector(
    uid: str,
    data: CollectorToggleSchema,
    user: dict = Depends(require_dairy_admin),
    service: CollectorService = Depends(_get_service),
):
    return await service.toggle_collector(
        uid, data.is_active, user.get("uid", "admin")
    )


@router.put("/{uid}/update", summary="Update collector name/mobile")
async def update_collector(
    uid: str,
    data: CollectorUpdateSchema,
    user: dict = Depends(require_dairy_admin),
    service: CollectorService = Depends(_get_service),
):
    return await service.update_collector(uid, data, user.get("uid", "admin"))


@router.put("/{uid}/reset-password", summary="Reset a collector's password")
async def reset_password(
    uid: str,
    user: dict = Depends(require_dairy_admin),
    service: CollectorService = Depends(_get_service),
):
    return await service.reset_password(uid, user.get("uid", "admin"))


@router.delete("/{uid}", summary="Delete a collector")
async def delete_collector(
    uid: str,
    user: dict = Depends(require_dairy_admin),
    service: CollectorService = Depends(_get_service),
):
    return await service.delete_collector(uid, user.get("uid", "admin"))
