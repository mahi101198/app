"""
app/api/v1/endpoints/pay.py
---------------------------
Public payment initialization endpoint.
The Android app deep-links to /pay?token=FIREBASE_ID_TOKEN&type=setup|renewal&plan_id=...
The web page calls this endpoint (passing the token as Bearer) to initialize payment.

Payment mode decision for `type=renewal`:
  - Tenant status is "active" or "grace"
      → payment_mode = "update_payment"  (existing Razorpay subscription mandate)
  - Tenant status is "expired" or "inactive" (or any other):
      → Check latest subscription doc for a live razorpay_subscription_id
          → If found AND Razorpay says it's not cancelled/completed:
              payment_mode = "update_payment"
          → Otherwise:
              payment_mode = "new_subscription"  (create fresh Razorpay subscription)

For `type=setup` a standard one-time Razorpay Order is still created.
"""
import logging
import uuid
from datetime import datetime, timezone

import razorpay
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import settings as cfg
from app.core.security import get_current_user
from app.db.database import get_db
from app.repositories.app_settings_repository import AppSettingsRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.services.app_settings_service import AppSettingsService
from app.services.payment_service import PaymentService

logger = logging.getLogger(__name__)
router = APIRouter()

# ── Statuses considered "live" on the Razorpay side ─────────────────────────
_RZ_LIVE_STATUSES = {"created", "authenticated", "active", "pending"}


def _get_payment_service(db=Depends(get_db)) -> PaymentService:
    return PaymentService(
        PaymentRepository(db),
        SubscriptionRepository(db),
        PlanRepository(db),
        UserRepository(db),
        TenantRepository(db),
        AppSettingsService(AppSettingsRepository(db)),
    )


def _rz_client() -> razorpay.Client:
    return razorpay.Client(auth=(cfg.RAZORPAY_KEY_ID, cfg.RAZORPAY_KEY_SECRET))


# ── Helpers ──────────────────────────────────────────────────────────────────

async def _resolve_plan(plan_id: str | None, plan_repo: PlanRepository) -> dict:
    """Fetch plan from DB; raise 400/404 on bad input."""
    if not plan_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="plan_id is required for renewal payments.",
        )
    plan = await plan_repo.get(plan_id)
    if not plan:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Plan '{plan_id}' not found.",
        )
    return plan


def _rz_subscription_is_live(rz_sub_id: str) -> bool:
    """Return True if the Razorpay subscription exists and is not cancelled/completed."""
    try:
        rz = _rz_client()
        sub = rz.subscription.fetch(rz_sub_id)
        return sub.get("status", "") in _RZ_LIVE_STATUSES
    except Exception as exc:
        logger.warning("Could not fetch Razorpay subscription %s: %s", rz_sub_id, exc)
        return False


# ── Main endpoint ─────────────────────────────────────────────────────────────

@router.get("/init", summary="Initialize public payment page (Android deep-link)")
async def init_payment(
    type: str,
    plan_id: str = None,
    current_user: dict = Depends(get_current_user),
    db=Depends(get_db),
    payment_service: PaymentService = Depends(_get_payment_service),
):
    """
    Called by the public /pay web page.

    The Firebase ID Token is passed as an HTTP Authorization Bearer header.
    Returns everything the frontend needs to open Razorpay Checkout, including:
      - payment_mode: "new_subscription" | "update_payment" | "order"
      - razorpay_subscription_id  (for subscription modes)
      - order_id                   (for setup/order mode)
      - plan_id, plan_name, amount, key_id, tenant info
    """
    tenant_id = current_user.get("tenant_id")
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This link is only valid for authenticated dairy owners.",
        )

    # ── Repos ─────────────────────────────────────────────────────────────────
    tenant_repo = TenantRepository(db)
    user_repo = UserRepository(db)
    plan_repo = PlanRepository(db)
    subscription_repo = SubscriptionRepository(db)
    payment_repo = PaymentRepository(db)
    app_settings_service = AppSettingsService(AppSettingsRepository(db))

    # ── Tenant & user details ─────────────────────────────────────────────────
    tenant = await tenant_repo.get_by_id(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found.")

    auth_user = await user_repo.get_by_uid(current_user.get("uid", ""))
    owner_name = (auth_user or {}).get("name", tenant.get("owner_name", ""))
    email = (auth_user or {}).get("email", tenant.get("email", ""))
    dairy_name = tenant.get("dairy_name", "Dairy")

    # ── Validate type ─────────────────────────────────────────────────────────
    if type not in ("setup", "renewal"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid payment type '{type}'. Use 'setup' or 'renewal'.",
        )

    # ══════════════════════════════════════════════════════════════════════════
    #  SETUP  – one-time Razorpay Order (unchanged)
    # ══════════════════════════════════════════════════════════════════════════
    if type == "setup":
        amount_inr = await app_settings_service.get_setup_fee()
        amount_paise = amount_inr * 100

        try:
            rz = _rz_client()
            receipt = f"pay_setup_{tenant_id[:8]}_{uuid.uuid4().hex[:8]}"
            rz_order = rz.order.create({
                "amount": amount_paise,
                "currency": "INR",
                "receipt": receipt,
                "notes": {
                    "tenant_id": tenant_id,
                    "payment_type": "setup",
                    "dairy_name": dairy_name,
                },
            })
        except Exception as exc:
            logger.exception("Razorpay order creation failed for tenant %s", tenant_id)
            raise HTTPException(status_code=500, detail=f"Payment gateway error: {exc}")

        # Persist pending payment record
        try:
            await payment_repo.create({
                "payment_id": str(uuid.uuid4()),
                "tenant_id": tenant_id,
                "amount": amount_inr,
                "payment_type": "setup",
                "order_id": rz_order["id"],
                "status": "pending",
                "plan_id": "",
                "created_at": datetime.now(timezone.utc).isoformat(),
            })
        except Exception:
            logger.warning("Could not persist pending payment for order %s", rz_order["id"])

        return {
            "tenant_id": tenant_id,
            "dairy_name": dairy_name,
            "owner_name": owner_name,
            "email": email,
            "payment_type": "setup",
            "payment_mode": "order",          # frontend uses order_id + verify endpoint
            "plan_id": None,
            "plan_name": None,
            "amount": amount_paise,           # paise for Razorpay SDK
            "currency": rz_order["currency"],
            "order_id": rz_order["id"],
            "razorpay_subscription_id": None,
            "key_id": cfg.RAZORPAY_KEY_ID,
        }

    # ══════════════════════════════════════════════════════════════════════════
    #  RENEWAL – Razorpay Subscription / mandate flow
    # ══════════════════════════════════════════════════════════════════════════
    plan = await _resolve_plan(plan_id, plan_repo)
    amount_inr = int(plan.get("price", 0))
    plan_name = plan.get("name", "Subscription")

    subscription_status = tenant.get("subscription_status", "expired")
    existing_sub = await subscription_repo.get_latest_for_tenant(tenant_id)

    # ── Decision: update_payment vs new_subscription ──────────────────────────
    #
    # RULE 1: If tenant is currently active or in grace → the Razorpay mandate
    #         exists; just let user update their payment method via the same
    #         subscription checkout (reuses existing razorpay_subscription_id).
    #
    # RULE 2: If tenant is expired / inactive / any other status:
    #         a) If their subscription doc holds a live razorpay_subscription_id
    #            on Razorpay's side → update_payment (reactivate / re-mandate)
    #         b) Otherwise → create a brand-new Razorpay subscription.

    payment_mode: str
    razorpay_subscription_id: str

    if subscription_status in ("active", "grace"):
        # ── RULE 1: active / grace → must have existing mandate ───────────────
        rz_sub_id = (existing_sub or {}).get("razorpay_subscription_id", "")
        if not rz_sub_id:
            # Edge case: status says active but no mandate stored → create fresh
            logger.warning(
                "Tenant %s is %s but has no razorpay_subscription_id — creating new subscription",
                tenant_id, subscription_status,
            )
            sub_data = await payment_service.create_razorpay_subscription(tenant_id, plan_id)
            razorpay_subscription_id = sub_data["razorpay_subscription_id"]
            payment_mode = "new_subscription"
        else:
            razorpay_subscription_id = rz_sub_id
            payment_mode = "update_payment"
            logger.info(
                "Tenant %s is %s → update_payment with sub %s",
                tenant_id, subscription_status, rz_sub_id,
            )

    else:
        # ── RULE 2: expired / inactive → check Razorpay for live mandate ──────
        rz_sub_id = (existing_sub or {}).get("razorpay_subscription_id", "")

        if rz_sub_id and _rz_subscription_is_live(rz_sub_id):
            # Existing Razorpay sub is still active on Razorpay's side
            razorpay_subscription_id = rz_sub_id
            payment_mode = "update_payment"
            logger.info(
                "Tenant %s is %s but Razorpay sub %s is still live → update_payment",
                tenant_id, subscription_status, rz_sub_id,
            )
        else:
            # No live mandate → create a brand-new Razorpay subscription
            logger.info(
                "Tenant %s is %s with no live mandate → creating new_subscription",
                tenant_id, subscription_status,
            )
            sub_data = await payment_service.create_razorpay_subscription(tenant_id, plan_id)
            razorpay_subscription_id = sub_data["razorpay_subscription_id"]
            payment_mode = "new_subscription"

    return {
        "tenant_id": tenant_id,
        "dairy_name": dairy_name,
        "owner_name": owner_name,
        "email": email,
        "payment_type": "renewal",
        "payment_mode": payment_mode,         # "new_subscription" | "update_payment"
        "plan_id": plan_id,
        "plan_name": plan_name,
        "amount": amount_inr * 100,           # paise for display consistency
        "currency": "INR",
        "order_id": None,                     # not used for subscription flow
        "razorpay_subscription_id": razorpay_subscription_id,
        "key_id": cfg.RAZORPAY_KEY_ID,
    }
