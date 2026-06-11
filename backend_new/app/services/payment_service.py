"""
app/services/payment_service.py
---------------------------------
Razorpay order creation + HMAC signature verification business logic.
"""
import hashlib
import hmac
import logging
import uuid
from datetime import datetime, timezone

import razorpay
from fastapi import HTTPException, status

from app.core.config import settings
from app.models.enums import PaymentStatus, PaymentType
from app.repositories.payment_repository import PaymentRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.tenant_repository import TenantRepository
from app.repositories.user_repository import UserRepository
from app.schemas.payment import CreateOrderSchema, VerifyPaymentSchema, VerifySubscriptionSchema
from app.services.app_settings_service import AppSettingsService

logger = logging.getLogger(__name__)

_razorpay_client = razorpay.Client(
    auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET)
)


class PaymentService:
    def __init__(
        self,
        payment_repo: PaymentRepository,
        subscription_repo: SubscriptionRepository,
        plan_repo: PlanRepository,
        user_repo: UserRepository,
        tenant_repo: TenantRepository,
        app_settings_service: AppSettingsService,
    ):
        self.payment_repo = payment_repo
        self.subscription_repo = subscription_repo
        self.plan_repo = plan_repo
        self.user_repo = user_repo
        self.tenant_repo = tenant_repo
        self.app_settings_service = app_settings_service

    async def create_order(self, data: CreateOrderSchema) -> dict:
        """Create a Razorpay order and persist a pending payment record."""
        
        # Override client amount with server-side actual amount
        actual_amount = data.amount
        if data.payment_type == PaymentType.SETUP:
            actual_amount = await self.app_settings_service.get_setup_fee()
        elif data.payment_type == PaymentType.RENEWAL:
            plan = await self.plan_repo.get(data.plan_id)
            if plan:
                actual_amount = int(plan["price"])

        try:
            order_data = {
                "amount": actual_amount * 100,  # paise
                "currency": "INR",
                "receipt": f"rcpt_{uuid.uuid4().hex[:20]}",
                "payment_capture": 1,
            }
            rz_order = _razorpay_client.order.create(data=order_data)
        except Exception as exc:
            logger.error("Razorpay order creation failed: %s", exc)
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Payment gateway error: {exc}",
            )

        payment_doc = {
            "payment_id": str(uuid.uuid4()),
            "tenant_id": data.tenant_id,
            "order_id": rz_order["id"],
            "amount": actual_amount,
            "status": PaymentStatus.PENDING,
            "payment_type": data.payment_type,
            "plan_id": data.plan_id or "",  # store plan_id so renewal can reference it
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await self.payment_repo.create(payment_doc)

        return {
            "success": True,
            "order_id": rz_order["id"],
            "amount": rz_order["amount"],
            "currency": rz_order["currency"],
            "key_id": settings.RAZORPAY_KEY_ID,
        }

    async def verify_payment(self, data: VerifyPaymentSchema) -> dict:
        """Verify HMAC signature and mark payment as successful."""
        # Verify Razorpay signature
        expected_sig = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode(),
            f"{data.order_id}|{data.payment_id}".encode(),
            hashlib.sha256,
        ).hexdigest()

        if expected_sig != data.signature:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid payment signature",
            )

        modified = await self.payment_repo.update_by_order_id(
            data.order_id,
            {
                "status": PaymentStatus.SUCCESS,
                "razorpay_payment_id": data.payment_id,
                "razorpay_signature": data.signature,
            },
        )
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Payment record not found",
            )

        payment = await self.payment_repo.get_by_order_id(data.order_id)

        # If renewal: extend subscription
        if data.payment_type == PaymentType.RENEWAL:
            await self._extend_subscription(data.tenant_id, payment)
        elif data.payment_type == PaymentType.SETUP:
            await self._complete_onboarding(data.tenant_id)

        return {
            "success": True,
            "message": "Payment verified successfully",
            "payment": payment,
        }

    async def handle_webhook(self, payload: bytes, signature: str) -> dict:
        """Verify Razorpay webhook signature and process event."""
        secret = settings.RAZORPAY_WEBHOOK_SECRET
        if secret:
            expected = hmac.new(secret.encode(), payload, hashlib.sha256).hexdigest()
            if expected != signature:
                raise HTTPException(
                    status_code=status.HTTP_400_BAD_REQUEST,
                    detail="Invalid webhook signature",
                )
        logger.info("Razorpay webhook received: %s", payload.decode()[:200])
        return {"status": "processed"}

    async def verify_subscription_payment(self, data: VerifySubscriptionSchema) -> dict:
        """Verify a Razorpay Subscription checkout payment and activate auto-pay.

        Razorpay sends three fields in the checkout handler after the user pays
        via a Subscription checkout (subscription_id-based, not order_id-based):
          - razorpay_payment_id
          - razorpay_subscription_id
          - razorpay_signature  = HMAC-SHA256(payment_id + "|" + subscription_id, secret)

        This is different from regular order-based HMAC.
        """
        # 1. Verify signature
        expected_sig = hmac.new(
            settings.RAZORPAY_KEY_SECRET.encode(),
            f"{data.razorpay_payment_id}|{data.razorpay_subscription_id}".encode(),
            hashlib.sha256,
        ).hexdigest()

        if expected_sig != data.razorpay_signature:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Invalid subscription payment signature",
            )

        # 2. Look up plan price
        plan = None
        if data.plan_id:
            try:
                plan = await self.plan_repo.get(data.plan_id)
            except Exception:
                pass

        plan_price = int(plan["price"]) if plan else 0
        plan_name = plan["name"] if plan else ""
        plan_id = data.plan_id or (plan["plan_id"] if plan else "starter")

        # 3. Record payment in Firestore
        payment_doc = {
            "payment_id": str(uuid.uuid4()),
            "tenant_id": data.tenant_id,
            "razorpay_payment_id": data.razorpay_payment_id,
            "razorpay_subscription_id": data.razorpay_subscription_id,
            "razorpay_signature": data.razorpay_signature,
            "payment_type": PaymentType.RENEWAL,
            "plan_id": plan_id,
            "plan_name": plan_name,
            "amount": plan_price,
            "status": PaymentStatus.SUCCESS,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await self.payment_repo.create(payment_doc)

        # 4. Extend/create the subscription (30 more days)
        await self._extend_subscription(data.tenant_id, payment_doc)

        # 5. Store razorpay_subscription_id on the subscription doc
        #    so webhook events (subscription.charged) can be matched back.
        sub = await self.subscription_repo.get_latest_for_tenant(data.tenant_id)
        if sub:
            await self.subscription_repo.update(
                sub["subscription_id"],
                {
                    "razorpay_subscription_id": data.razorpay_subscription_id,
                    "plan_id": plan_id,
                    "plan_name": plan_name,
                    "amount": plan_price,
                    "auto_renew": True,
                    "is_trial": False,
                },
            )
        logger.info(
            "Subscription payment verified: tenant=%s plan=%s sub_id=%s",
            data.tenant_id, plan_id, data.razorpay_subscription_id,
        )
        return {
            "success": True,
            "message": f"Auto-pay activated! ₹{plan_price}/month will be charged automatically.",
            "payment": payment_doc,
        }

    # ── Internal ──────────────────────────────────────────────────────────────


    async def _extend_subscription(self, tenant_id: str, payment: dict) -> None:
        """Extend existing subscription by 30 days, or create a new one if none exists.

        IMPORTANT: Always syncs active_subscription_id back to the tenant document
        so that /api/v1/auth/me returns the correct value and the middleware
        lets the user through to /dairy-admin-dashboard.
        """
        from datetime import timedelta, datetime as dt
        import uuid

        sub = await self.subscription_repo.get_latest_for_tenant(tenant_id)
        now = dt.now(timezone.utc)
        plan_id = payment.get("plan_id") or "starter"
        plan_name = payment.get("plan_name", "")
        plan_price = payment.get("amount", 0)

        if sub:
            # Extend from end_date if still active, else from now
            try:
                end_date = dt.fromisoformat(sub["end_date"].replace("Z", "+00:00"))
            except Exception:
                end_date = now
            # If already expired extend from now, otherwise from end_date
            base = end_date if end_date > now else now
            new_end = base + timedelta(days=30)
            await self.subscription_repo.update(
                sub["subscription_id"],
                {
                    "end_date": new_end.isoformat(),
                    "status": "active",
                    "last_payment_date": now.isoformat(),
                    "payment_id": payment.get("payment_id"),
                },
            )
            sub_id = sub["subscription_id"]
            new_end_iso = new_end.isoformat()
        else:
            # No subscription yet — create a fresh 30-day one
            try:
                plan = await self.plan_repo.get(plan_id)
            except Exception:
                plan = None
            plan_name = plan["name"] if plan else (plan_name or "Starter Plan")
            plan_price = plan["price"] if plan else plan_price

            new_end = now + timedelta(days=30)
            sub_id = f"sub_{tenant_id}_{int(now.timestamp())}"
            new_end_iso = new_end.isoformat()
            sub_doc = {
                "subscription_id": sub_id,
                "tenant_id": tenant_id,
                "plan_id": plan_id,
                "plan_name": plan_name,
                "amount": plan_price,
                "status": "active",
                "start_date": now.isoformat(),
                "end_date": new_end_iso,
                "last_payment_date": now.isoformat(),
                "payment_id": payment.get("payment_id"),
                "created_at": now.isoformat(),
                "total_days": 30,
            }
            await self.subscription_repo.create(sub_doc)

        # ── Sync tenant quick-status fields so middleware sees active_subscription_id ──
        tenant_updates = {
            "active_subscription_id": sub_id,
            "active_plan_id": plan_id,
            "active_plan_name": plan_name,
            "status": "active",               # tenant account is now live
            "subscription_status": "active",
            "subscription_end_date": new_end_iso,
            "subscription_amount": plan_price,
            "is_trial": False,
        }
        await self.tenant_repo.update(tenant_id, tenant_updates)
        logger.info(
            "Tenant %s subscription synced → plan=%s sub_id=%s ends=%s",
            tenant_id, plan_id, sub_id, new_end_iso,
        )

    async def _complete_onboarding(self, tenant_id: str) -> None:
        """Mark onboarding_completed = True.
        No subscription is created here — the tenant is redirected to
        /select-plan to choose a paid plan and set up Razorpay auto-pay.
        Initial subscription_status is set to expired so mobile app blocks access
        and prompts plan selection/payment.
        """
        await self.tenant_repo.update(
            tenant_id,
            {
                "onboarding_completed": True,
                "subscription_status": "expired",
                "active_plan_id": "starter",
            }
        )

        tenant = await self.tenant_repo.get(tenant_id)
        if tenant and "owner_uid" in tenant:
            await self.user_repo.update(tenant["owner_uid"], {"onboarding_completed": True})

        logger.info("Onboarding completed for tenant=%s — awaiting plan selection", tenant_id)

    async def create_razorpay_subscription(self, tenant_id: str, plan_id: str) -> dict:
        """
        Create a Razorpay Subscription (auto-pay mandate) for a tenant.

        Flow:
          1. Fetch plan from Firestore — validate plan_id is real (not 'none').
          2. Use the stored razorpay_plan_id (already created during setup).
             If missing for any reason, create a new Razorpay plan and save it.
          3. Create a Razorpay Subscription linked to that plan.
          4. Save razorpay_subscription_id on the tenant's current subscription doc.
          5. Return subscription_id + key_id for the frontend Checkout.
        """
        # Normalise plan_id — reject 'none', empty, or invalid values
        VALID_PLANS = {"starter", "growth", "enterprise"}
        if not plan_id or plan_id.lower() in ("none", "null", "undefined", ""):
            plan_id = "starter"
        if plan_id not in VALID_PLANS:
            plan_id = "starter"

        plan = await self.plan_repo.get(plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail=f"Plan '{plan_id}' not found in database",
            )

        # Use the stored Razorpay plan ID — no need to re-create every time.
        # Razorpay plans are immutable; a plan is created ONCE per price version.
        rz_plan_id = plan.get("razorpay_plan_id", "")

        if not rz_plan_id:
            # Fallback: plan was never pushed to Razorpay — create it now and save.
            logger.warning("Plan %s has no razorpay_plan_id; creating on-the-fly", plan_id)
            try:
                rz_plan = _razorpay_client.plan.create({
                    "period": "monthly",
                    "interval": 1,
                    "item": {
                        "name": plan.get("name", f"DairyBook {plan_id.title()} Plan"),
                        "amount": int(plan["price"]) * 100,
                        "currency": "INR",
                        "description": f"DairyBook {plan.get('name', plan_id)} – monthly auto-pay",
                    },
                    "notes": {"plan_id": plan_id},
                })
                rz_plan_id = rz_plan["id"]
                await self.plan_repo.update(plan_id, {"razorpay_plan_id": rz_plan_id})
                logger.info("Created Razorpay plan %s for %s", rz_plan_id, plan_id)
            except Exception as exc:
                logger.error("Razorpay plan creation failed for %s: %s", plan_id, repr(exc))
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail=f"Failed to create Razorpay plan: {repr(exc)}",
                )

        # Create Razorpay Subscription (links plan + tenant, sets up mandate)
        try:
            rz_sub = _razorpay_client.subscription.create({
                "plan_id": rz_plan_id,
                "customer_notify": 1,
                "quantity": 1,
                "total_count": 120,   # 10 years — effectively indefinite
                "notes": {"tenant_id": tenant_id, "plan_id": plan_id},
            })
        except Exception as exc:
            logger.error("Razorpay subscription creation failed: %s", repr(exc))
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to create Razorpay subscription: {repr(exc)}",
            )

        # Store metadata on the tenant's current subscription doc
        current_sub = await self.subscription_repo.get_latest_for_tenant(tenant_id)
        if current_sub:
            await self.subscription_repo.update(
                current_sub["subscription_id"],
                {
                    "razorpay_subscription_id": rz_sub["id"],
                    "razorpay_short_url": rz_sub.get("short_url", ""),
                    "razorpay_plan_id": rz_plan_id,
                    "auto_renew": True,
                }
            )

        logger.info(
            "Razorpay subscription created: tenant=%s plan=%s rz_sub=%s",
            tenant_id, plan_id, rz_sub["id"],
        )
        return {
            "success": True,
            "razorpay_subscription_id": rz_sub["id"],
            "short_url": rz_sub.get("short_url", ""),
            "plan_name": plan.get("name", plan_id.title() + " Plan"),
            "amount": int(plan["price"]),
            "key_id": settings.RAZORPAY_KEY_ID,
        }

    async def process_subscription_webhook(self, event: str, payload: dict) -> dict:
        """Handle Razorpay subscription webhook events for auto-renewal."""
        from datetime import timedelta, datetime as dt

        entity = (
            payload.get("payload", {})
            .get("subscription", {})
            .get("entity", {})
        )
        notes = entity.get("notes", {})
        tenant_id = notes.get("tenant_id")
        if not tenant_id:
            logger.warning("Subscription webhook missing tenant_id: %s", event)
            return {"status": "ignored"}

        if event == "subscription.charged":
            sub = await self.subscription_repo.get_latest_for_tenant(tenant_id)
            now = dt.now(timezone.utc)
            if sub:
                try:
                    end_date = dt.fromisoformat(sub["end_date"].replace("Z", "+00:00"))
                    if end_date.tzinfo is None:
                        end_date = end_date.replace(tzinfo=timezone.utc)
                except Exception:
                    end_date = now
                base = end_date if end_date > now else now
                new_end = base + timedelta(days=30)
                await self.subscription_repo.update(
                    sub["subscription_id"],
                    {
                        "end_date": new_end.isoformat(),
                        "status": "active",
                        "last_payment_date": now.isoformat(),
                        "is_trial": False,
                        "auto_renewed_at": now.isoformat(),
                        "total_days": 30,
                    }
                )
                # Also re-activate tenant account on successful auto-pay
                await self.tenant_repo.update(
                    tenant_id,
                    {
                        "status": "active",
                        "subscription_status": "active",
                        "subscription_end_date": new_end.isoformat(),
                    }
                )
                logger.info("Auto-renewed tenant=%s sub until %s", tenant_id, new_end.date())

        elif event == "subscription.halted":
            # Razorpay tried to auto-charge but payment failed (insufficient funds,
            # expired card, UPI decline, etc.).  Razorpay will retry up to its
            # configured retry limit; if all retries fail the subscription moves to
            # halted state and will eventually be cancelled.
            # We flip subscription status → 'grace' so the SubscriptionBanner shows
            # a warning banner prompting the user to update their payment method.
            sub = await self.subscription_repo.get_latest_for_tenant(tenant_id)
            if sub:
                await self.subscription_repo.update(
                    sub["subscription_id"],
                    {
                        "status": "grace",
                        "razorpay_subscription_status": "halted",
                        "payment_failure_at": dt.now(timezone.utc).isoformat(),
                    }
                )
                # Also update tenant account — mark inactive since payment failed
                await self.tenant_repo.update(
                    tenant_id,
                    {
                        "status": "inactive",
                        "subscription_status": "grace",
                    },
                )
                logger.warning(
                    "Subscription HALTED (payment failed) for tenant=%s — status → grace, tenant → inactive",
                    tenant_id,
                )

        elif event in ("subscription.cancelled", "subscription.completed"):
            sub = await self.subscription_repo.get_latest_for_tenant(tenant_id)
            if sub:
                await self.subscription_repo.update(
                    sub["subscription_id"],
                    {"auto_renew": False, "razorpay_subscription_status": event.split(".")[1]}
                )
        return {"status": "processed"}

    # ── Payment Method Update ─────────────────────────────────────────────────

    async def get_subscription_manage_url(self, tenant_id: str) -> dict:
        """
        Return the Razorpay-hosted subscription management URL.

        Razorpay attaches a `short_url` to every Subscription object.
        When the user visits it they can update their payment method
        (card / UPI / bank account) and see upcoming charges.
        We cache short_url on the subscription doc; if missing we re-fetch
        it from the Razorpay API.
        """
        sub = await self.subscription_repo.get_latest_for_tenant(tenant_id)
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No subscription found for this tenant",
            )

        rz_sub_id = sub.get("razorpay_subscription_id")
        if not rz_sub_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Auto-pay has not been set up yet. Please subscribe first.",
            )

        # Return cached short_url if already present
        short_url = sub.get("razorpay_short_url", "")

        if not short_url:
            try:
                rz_sub = _razorpay_client.subscription.fetch(rz_sub_id)
                short_url = rz_sub.get("short_url", "")
                if short_url:
                    await self.subscription_repo.update(
                        sub["subscription_id"],
                        {"razorpay_short_url": short_url},
                    )
            except Exception as exc:
                logger.error(
                    "Failed to fetch Razorpay subscription %s: %s", rz_sub_id, repr(exc)
                )
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="Could not retrieve subscription details from Razorpay.",
                )

        if not short_url:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Manage URL unavailable. Contact support.",
            )

        return {
            "success": True,
            "manage_url": short_url,
            "razorpay_subscription_id": rz_sub_id,
            "message": "Visit this URL to update your payment method",
        }

    # ── Cancel Auto-Pay ───────────────────────────────────────────────────────

    async def cancel_subscription(self, tenant_id: str, cancel_immediately: bool = False) -> dict:
        """
        Cancel the tenant's Razorpay auto-pay subscription.

        cancel_immediately=False (default) → cancels at END of current billing
          cycle so the tenant keeps access for the period already paid for.
        cancel_immediately=True → revokes mandate right now.

        After cancelling on Razorpay we update Firestore:
          - auto_renew = False
          - razorpay_subscription_status = 'cancelled'
          Subscription status stays 'active' until expiry; the nightly cron
          transitions it to 'expired'.
        """
        from datetime import datetime as _dt

        sub = await self.subscription_repo.get_latest_for_tenant(tenant_id)
        if not sub:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No subscription found for this tenant",
            )

        rz_sub_id = sub.get("razorpay_subscription_id")
        if not rz_sub_id:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="No Razorpay auto-pay mandate found. Nothing to cancel.",
            )

        try:
            _razorpay_client.subscription.cancel(
                rz_sub_id,
                {"cancel_at_cycle_end": 0 if cancel_immediately else 1},
            )
        except Exception as exc:
            logger.error(
                "Razorpay cancel failed: tenant=%s rz_sub=%s err=%s",
                tenant_id, rz_sub_id, repr(exc),
            )
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to cancel auto-pay with Razorpay: {repr(exc)}",
            )

        await self.subscription_repo.update(
            sub["subscription_id"],
            {
                "auto_renew": False,
                "razorpay_subscription_status": "cancelled",
                "cancelled_at": _dt.utcnow().isoformat(),
            },
        )

        logger.info(
            "Auto-pay cancelled: tenant=%s rz_sub=%s immediate=%s",
            tenant_id, rz_sub_id, cancel_immediately,
        )

        end_date = sub.get("end_date") or sub.get("current_period_end", "")
        return {
            "success": True,
            "message": (
                "Auto-pay cancelled immediately."
                if cancel_immediately
                else (
                    f"Auto-pay cancelled. You retain access until "
                    f"{end_date[:10] if end_date else 'end of billing period'}."
                )
            ),
            "auto_renew": False,
        }
