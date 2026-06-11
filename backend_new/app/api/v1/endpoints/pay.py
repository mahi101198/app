"""
app/api/v1/endpoints/pay.py
---------------------------
Public payment initialization endpoint.
The Android app deep-links to /pay?token=FIREBASE_ID_TOKEN&type=setup|renewal&plan_id=...
The web page calls this endpoint (passing the token as Bearer) to create a Razorpay order
and get everything needed to open the checkout SDK.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from app.db.database import get_db
from app.services.app_settings_service import AppSettingsService
from app.repositories.app_settings_repository import AppSettingsRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.repositories.payment_repository import PaymentRepository
from app.core.security import get_current_user
from app.core.config import settings as cfg
import razorpay
import uuid
import logging

logger = logging.getLogger(__name__)
router = APIRouter()


def _get_app_settings_service(db=Depends(get_db)) -> AppSettingsService:
    return AppSettingsService(AppSettingsRepository(db))


@router.get("/init", summary="Initialize public payment page (Android deep-link)")
async def init_payment(
    type: str,
    plan_id: str = None,
    current_user: dict = Depends(get_current_user),
    app_settings_service: AppSettingsService = Depends(_get_app_settings_service),
    db=Depends(get_db),
):
    """
    Called by the public /pay web page.

    The Firebase ID Token is passed as an HTTP Authorization Bearer header.
    The tenant_id is derived from the authenticated token — the client does NOT
    need to supply it (avoids tampering).

    Returns a Razorpay order + amount derived exclusively from the database.
    """
    tenant_id = current_user.get("tenant_id")
    if not tenant_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This link is only valid for authenticated dairy owners.",
        )

    # ── Fetch tenant details ──────────────────────────────────────────────────
    tenant_repo = TenantRepository(db)
    tenant = await tenant_repo.get_by_id(tenant_id)
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found.")

    # ── Fetch user details for prefill ────────────────────────────────────────
    user_repo = UserRepository(db)
    auth_user = await user_repo.get_by_uid(current_user.get("uid", ""))
    owner_name = auth_user.get("name", tenant.get("owner_name", "")) if auth_user else tenant.get("owner_name", "")
    email = auth_user.get("email", tenant.get("email", "")) if auth_user else tenant.get("email", "")

    dairy_name = tenant.get("dairy_name", "Dairy")

    # ── Determine amount from DB only — never trust client input ─────────────
    if type == "setup":
        amount_inr = await app_settings_service.get_setup_fee()
        plan_name = None
    elif type == "renewal":
        if not plan_id:
            raise HTTPException(status_code=400, detail="plan_id is required for renewal payments.")
        plan_repo = PlanRepository(db)
        plan = await plan_repo.get(plan_id)
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found.")
        amount_inr = int(plan.get("price", 0))
        plan_name = plan.get("name", "Subscription")
    else:
        raise HTTPException(status_code=400, detail=f"Invalid payment type '{type}'. Use 'setup' or 'renewal'.")

    # Razorpay expects amount in paise (×100)
    amount_paise = amount_inr * 100

    # ── Create Razorpay order ─────────────────────────────────────────────────
    try:
        rz_client = razorpay.Client(auth=(cfg.RAZORPAY_KEY_ID, cfg.RAZORPAY_KEY_SECRET))
        receipt = f"pay_{type}_{tenant_id[:8]}_{uuid.uuid4().hex[:8]}"
        rz_order = rz_client.order.create({
            "amount": amount_paise,
            "currency": "INR",
            "receipt": receipt,
            "notes": {
                "tenant_id": tenant_id,
                "payment_type": type,
                "dairy_name": dairy_name,
            },
        })
    except Exception as exc:
        logger.exception("Razorpay order creation failed for tenant %s", tenant_id)
        raise HTTPException(status_code=500, detail=f"Payment gateway error: {exc}")

    # ── Persist a pending payment record ──────────────────────────────────────
    from datetime import datetime, timezone
    try:
        payment_repo = PaymentRepository(db)
        await payment_repo.create({
            "payment_id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "amount": amount_inr,
            "payment_type": type,
            "order_id": rz_order["id"],
            "status": "pending",
            "plan_id": plan_id or "",
            "created_at": datetime.now(timezone.utc).isoformat(),
        })
    except Exception:
        logger.warning("Could not persist pending payment record for order %s", rz_order["id"])

    return {
        "tenant_id": tenant_id,
        "dairy_name": dairy_name,
        "owner_name": owner_name,
        "email": email,
        "payment_type": type,
        "plan_id": plan_id,
        "plan_name": plan_name,
        "amount": amount_paise,          # in paise for Razorpay SDK
        "currency": rz_order["currency"],
        "order_id": rz_order["id"],
        "key_id": cfg.RAZORPAY_KEY_ID,
    }
