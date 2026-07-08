"""
app/api/v1/endpoints/tenants.py
---------------------------------
Tenant profile endpoints.
"""
from fastapi import APIRouter, Depends

from app.core.security import get_current_user, require_dairy_admin, tenant_guard
from app.db.database import get_db
from app.repositories.collection_repository import CollectionRepository
from app.repositories.audit_repository import AuditRepository
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.schemas.tenant import TenantUpdateSchema
from app.services.tenant_service import TenantService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> TenantService:
    return TenantService(
        TenantRepository(db),
        UserRepository(db),
        CollectionRepository(db),
        AuditRepository(db),
    )


@router.get("/profile/{tenant_id}", summary="Get tenant profile")
async def get_profile(
    tenant_id: str,
    user: dict = Depends(get_current_user),
    service: TenantService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.get_profile(tenant_id)


@router.put("/profile/{tenant_id}", summary="Update tenant profile (PUT)")
@router.patch("/profile/{tenant_id}", summary="Update tenant profile (PATCH)")
async def update_profile(
    tenant_id: str,
    data: TenantUpdateSchema,
    user: dict = Depends(require_dairy_admin),
    service: TenantService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.update_profile(tenant_id, data, user.get("uid", "admin"))


@router.post("/profile/{tenant_id}/logo", summary="Update tenant logo URL")
async def update_logo(
    tenant_id: str,
    logo_url: str,
    user: dict = Depends(require_dairy_admin),
    service: TenantService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.update_logo(tenant_id, logo_url, user.get("uid", "admin"))


@router.get("/stats/{tenant_id}", summary="Get tenant stats")
async def get_stats(
    tenant_id: str,
    user: dict = Depends(get_current_user),
    service: TenantService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.get_stats(tenant_id)
