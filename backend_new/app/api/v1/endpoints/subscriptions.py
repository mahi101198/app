"""
app/api/v1/endpoints/subscriptions.py
----------------------------------------
Subscription management endpoints.
"""
from fastapi import APIRouter, Depends

from app.core.security import get_current_user, tenant_guard
from app.db.database import get_db
from app.repositories.payment_repository import PaymentRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tenant_repository import TenantRepository
from app.services.subscription_service import SubscriptionService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> SubscriptionService:
    return SubscriptionService(
        SubscriptionRepository(db),
        PaymentRepository(db),
        PlanRepository(db),
        TenantRepository(db),   # enables tenant quick-status sync on renewal
    )


@router.get("/plans", summary="Get all available subscription plans")
async def get_plans(service: SubscriptionService = Depends(_get_service)):
    return await service.get_plans()


@router.get("/current/{tenant_id}", summary="Get current subscription")
async def get_current(
    tenant_id: str,
    user: dict = Depends(get_current_user),
    service: SubscriptionService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.get_current(tenant_id)


@router.get("/history/{tenant_id}", summary="Get payment history for a tenant")
async def get_history(
    tenant_id: str,
    user: dict = Depends(get_current_user),
    service: SubscriptionService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.get_payment_history(tenant_id)


@router.post("/create", summary="Create a subscription after payment")
async def create_subscription(
    tenant_id: str,
    plan_id: str,
    payment_id: str,
    user: dict = Depends(get_current_user),
    service: SubscriptionService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.create(tenant_id, plan_id, payment_id)
