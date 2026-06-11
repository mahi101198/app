"""
app/api/v1/endpoints/super_admin.py
--------------------------------------
Super admin endpoints.
"""
from fastapi import APIRouter, Depends

from app.core.security import require_super_admin
from app.db.database import get_db
from app.repositories.payment_repository import PaymentRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.repositories.dispute_repository import DisputeRepository
from app.repositories.collection_repository import CollectionRepository
from app.schemas.super_admin import (
    PlanCreateSchema,
    PlanUpdateSchema,
    TenantStatusUpdateSchema,
    SubscriptionPlanUpdateSchema,
    SubscriptionExtendSchema,
)
from app.schemas.dispute import DisputeStatusUpdateSchema
from app.services.super_admin_service import SuperAdminService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> SuperAdminService:
    return SuperAdminService(
        TenantRepository(db),
        SubscriptionRepository(db),
        PaymentRepository(db),
        UserRepository(db),
        PlanRepository(db),
        DisputeRepository(db),
        CollectionRepository(db),
    )


# ── Dashboard ─────────────────────────────────────────────────────────────────

@router.get("/stats", summary="Super admin dashboard stats")
async def get_stats(
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.get_stats()


# ── Tenants ───────────────────────────────────────────────────────────────────

@router.get("/tenants", summary="List all tenants")
async def list_tenants(
    status: str = None,
    search: str = None,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.list_tenants(status, search)


@router.get("/tenants/{tenant_id}", summary="Get tenant detail")
async def get_tenant_detail(
    tenant_id: str,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.get_tenant_detail(tenant_id)


@router.put("/tenants/{tenant_id}/status", summary="Update tenant status")
async def update_tenant_status(
    tenant_id: str,
    data: TenantStatusUpdateSchema,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.update_tenant_status(tenant_id, data.status)


# ── Subscriptions ─────────────────────────────────────────────────────────────

@router.get("/subscriptions", summary="List all subscriptions")
async def list_subscriptions(
    status: str = None,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.list_subscriptions(status)


# ── Revenue ───────────────────────────────────────────────────────────────────

@router.get("/revenue", summary="Get revenue analytics")
async def get_revenue(
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.get_revenue()


# ── Plans ─────────────────────────────────────────────────────────────────────

@router.get("/plans", summary="List all plans")
async def list_plans(
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.list_plans()


@router.post("/plans", summary="Create a subscription plan")
async def create_plan(
    data: PlanCreateSchema,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.create_plan(data)


@router.put("/plans/{plan_id}", summary="Update a subscription plan")
async def update_plan(
    plan_id: str,
    data: PlanUpdateSchema,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.update_plan(plan_id, data)


# ── Users ─────────────────────────────────────────────────────────────────────

@router.get("/users", summary="List all users (all roles)")
async def list_users(
    search: str = None,
    tenant_id: str = None,
    status: str = None,
    role: str = None,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.list_users(search=search, tenant_id=tenant_id, status=status, role=role)


# ── Platform Health ───────────────────────────────────────────────────────────

@router.get("/platform-health", summary="Platform health metrics")
async def get_platform_health(
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.get_platform_health()


# ── Billing Disputes ──────────────────────────────────────────────────────────

@router.get("/billing-disputes", summary="List all billing disputes")
async def list_disputes(
    status: str = None,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.list_disputes(status)


@router.put("/billing-disputes/{dispute_id}", summary="Update billing dispute status")
async def update_dispute(
    dispute_id: str,
    data: DisputeStatusUpdateSchema,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.update_dispute(dispute_id, data)


# ── Subscription Admin Actions ────────────────────────────────────────────────

@router.post("/subscriptions/{sub_id}/extend", summary="Extend a tenant subscription")
async def extend_subscription(
    sub_id: str,
    data: SubscriptionExtendSchema,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.extend_subscription(sub_id, data.days)


@router.put("/subscriptions/{sub_id}/plan", summary="Update a subscription plan (admin)")
async def update_subscription_plan(
    sub_id: str,
    data: SubscriptionPlanUpdateSchema,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.update_subscription_plan(sub_id, data.plan)


# ── Collectors (delete) ───────────────────────────────────────────────────────

@router.delete("/collectors/{uid}", summary="Delete a collector (super admin)")
async def delete_collector_admin(
    uid: str,
    _user: dict = Depends(require_super_admin),
    service: SuperAdminService = Depends(_get_service),
):
    return await service.delete_collector(uid)
