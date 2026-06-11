"""
app/api/v1/endpoints/payments.py
----------------------------------
Payment endpoints: order creation, verification, Razorpay auto-subscriptions, and webhooks.

Two payment flows:
  1. Setup Fee  → one-time Razorpay Order  (create-order + verify)
  2. Plan/Renew → Razorpay Subscription    (create-subscription + verify-subscription)
     Razorpay handles recurring monthly charges; webhook extends the subscription each month.
"""
import json
from fastapi import APIRouter, Depends, Request

from app.core.security import require_dairy_admin, get_current_user, tenant_guard
from app.db.database import get_db
from app.repositories.payment_repository import PaymentRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.repositories.app_settings_repository import AppSettingsRepository
from app.schemas.payment import CreateOrderSchema, VerifyPaymentSchema, VerifySubscriptionSchema
from app.services.payment_service import PaymentService
from app.services.app_settings_service import AppSettingsService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> PaymentService:
    return PaymentService(
        PaymentRepository(db),
        SubscriptionRepository(db),
        PlanRepository(db),
        UserRepository(db),
        TenantRepository(db),
        AppSettingsService(AppSettingsRepository(db)),
    )


# ── Flow 1: Setup Fee (one-time) ─────────────────────────────────────────────

@router.post("/create-order", summary="Create a one-time Razorpay payment order (setup fee)")
async def create_order(
    data: CreateOrderSchema,
    user: dict = Depends(require_dairy_admin),
    service: PaymentService = Depends(_get_service),
):
    return await service.create_order(data)


@router.post("/verify", summary="Verify Razorpay one-time payment signature")
async def verify_payment(
    data: VerifyPaymentSchema,
    user: dict = Depends(require_dairy_admin),
    service: PaymentService = Depends(_get_service),
):
    return await service.verify_payment(data)


# ── Flow 2: Plan Subscription (auto-pay / recurring) ─────────────────────────

@router.post(
    "/create-subscription",
    summary="Step 1 – Create a Razorpay Subscription object (auto-pay mandate)",
)
async def create_subscription(
    tenant_id: str,
    plan_id: str,
    user: dict = Depends(get_current_user),
    service: PaymentService = Depends(_get_service),
):
    """
    Creates a Razorpay Plan + Subscription.
    Returns razorpay_subscription_id and key_id — open Razorpay Checkout
    with subscription_id (NOT order_id).  Razorpay handles the first charge
    AND all future monthly charges automatically.
    """
    tenant_guard(tenant_id, user)
    return await service.create_razorpay_subscription(tenant_id, plan_id)


@router.post(
    "/verify-subscription",
    summary="Step 2 – Verify Razorpay Subscription checkout payment and activate auto-pay",
)
async def verify_subscription(
    data: VerifySubscriptionSchema,
    user: dict = Depends(require_dairy_admin),
    service: PaymentService = Depends(_get_service),
):
    """
    Called after Razorpay Subscription checkout completes.
    Verifies HMAC(payment_id|subscription_id), records the payment,
    extends the subscription 30 days, and stores razorpay_subscription_id
    so future monthly auto-debits are matched via webhook.
    """
    return await service.verify_subscription_payment(data)


# ── Webhook ───────────────────────────────────────────────────────────────────

@router.post("/webhook", summary="Razorpay webhook handler", include_in_schema=False)
async def payment_webhook(
    request: Request,
    service: PaymentService = Depends(_get_service),
):
    """
    Handles both payment and subscription webhook events from Razorpay.
    subscription.charged → extends tenant subscription by 30 days automatically.
    """
    payload_bytes = await request.body()
    signature = request.headers.get("X-Razorpay-Signature", "")

    # Verify HMAC first — rejects any tampered request
    await service.handle_webhook(payload_bytes, signature)

    # Parse event and dispatch to the appropriate handler
    try:
        payload = json.loads(payload_bytes)
        event = payload.get("event", "")
        # Handle all subscription lifecycle events + payment.failed
        if event.startswith("subscription.") or event == "payment.failed":
            await service.process_subscription_webhook(event, payload)
    except Exception:
        pass  # Never fail a webhook ACK on parse/dispatch errors

    return {"status": "ok"}


# ── Payment Method Update ─────────────────────────────────────────────────────

@router.get(
    "/manage-subscription-url",
    summary="Get Razorpay hosted URL to update payment method",
)
async def get_manage_subscription_url(
    tenant_id: str,
    user: dict = Depends(require_dairy_admin),
    service: PaymentService = Depends(_get_service),
):
    """
    Returns the Razorpay-hosted subscription management page URL.
    The user can visit this URL to update their card / UPI / bank account
    without leaving Razorpay's secure environment.
    Also useful when the subscription is in grace period due to payment failure.
    """
    tenant_guard(tenant_id, user)
    return await service.get_subscription_manage_url(tenant_id)


# ── Cancel Auto-Pay ───────────────────────────────────────────────────────────

@router.post(
    "/cancel-subscription",
    summary="Cancel Razorpay auto-pay subscription (at end of current cycle)",
)
async def cancel_subscription(
    tenant_id: str,
    cancel_immediately: bool = False,
    user: dict = Depends(require_dairy_admin),
    service: PaymentService = Depends(_get_service),
):
    """
    Cancels the tenant's Razorpay auto-pay mandate.

    - cancel_immediately=false (default): mandate cancelled at end of current
      billing period — user keeps access until their paid-for period ends.
    - cancel_immediately=true: revokes mandate instantly (use with caution).

    Firestore is updated: auto_renew=False, razorpay_subscription_status='cancelled'.
    The daily cron transitions status→expired on the end date.
    """
    tenant_guard(tenant_id, user)
    return await service.cancel_subscription(tenant_id, cancel_immediately)

