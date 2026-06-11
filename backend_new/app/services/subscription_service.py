"""
app/services/subscription_service.py
--------------------------------------
Business logic for subscription management.
"""
import logging
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, status

from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.tenant_repository import TenantRepository
from app.models.enums import SubscriptionStatus

logger = logging.getLogger(__name__)


# Display names used both in get_current() and create()
_PLAN_DISPLAY_NAMES = {
    "starter": "Starter Plan",
    "growth": "Growth Plan",
    "enterprise": "Enterprise Plan",
    "trial": "15-Day Free Trial",
    "none": "No Active Plan",
}


class SubscriptionService:
    def __init__(
        self,
        sub_repo: SubscriptionRepository,
        payment_repo: PaymentRepository,
        plan_repo: PlanRepository,
        tenant_repo: TenantRepository = None,
    ):
        self.sub_repo = sub_repo
        self.payment_repo = payment_repo
        self.plan_repo = plan_repo
        self.tenant_repo = tenant_repo

    async def get_current(self, tenant_id: str) -> dict:
        """Return the most recent subscription with lifecycle status computed."""
        sub = await self.sub_repo.get_latest_for_tenant(tenant_id)
        if not sub:
            return {
                "subscription_id": None,
                "tenant_id": tenant_id,
                "plan": "none",
                "plan_name": "No Active Plan",
                "plan_price": 0,
                "status": "none",
                "days_remaining": 0,
                "days_since_expiry": 0,
                "total_days": 0,
                "is_trial": False,
                "current_period_start": None,
                "current_period_end": None,
                "end_date": None,
            }

        # Parse end_date safely (handle both naive and tz-aware ISO strings)
        end_date_str = sub["end_date"].replace("Z", "+00:00")
        try:
            end_date = datetime.fromisoformat(end_date_str)
        except ValueError:
            end_date = datetime.fromisoformat(sub["end_date"])
        if end_date.tzinfo is None:
            end_date = end_date.replace(tzinfo=timezone.utc)

        now = datetime.now(timezone.utc)
        delta_days = (end_date - now).days          # positive = days left; negative = days expired
        days_remaining = max(0, delta_days)
        days_since_expiry = max(0, -delta_days)     # 0 while active, grows after expiry

        # ── Lifecycle status ──────────────────────────────────────────────────
        is_trial = sub.get("is_trial", False)
        if delta_days > 0:
            if is_trial:
                computed_status = "trial" if days_remaining > 3 else "trial_expiring"
            else:
                computed_status = "active" if days_remaining > 7 else "expiring_soon"
        else:
            # Expired — grace 0-2 days, locked 3+ days
            computed_status = "grace" if days_since_expiry <= 2 else "locked"

        # Normalize field names for frontend
        sub["status"] = computed_status
        sub["days_remaining"] = days_remaining
        sub["days_since_expiry"] = days_since_expiry
        sub["is_trial"] = is_trial
        sub["current_period_start"] = sub.get("start_date")
        sub["current_period_end"] = sub.get("end_date")
        sub["plan_price"] = sub.get("amount", 0)

        # Compute total_days from start→end if not stored
        if not sub.get("total_days"):
            try:
                start_str = sub.get("start_date", sub["end_date"])
                start_dt = datetime.fromisoformat(start_str.replace("Z", "+00:00"))
                if start_dt.tzinfo is None:
                    start_dt = start_dt.replace(tzinfo=timezone.utc)
                sub["total_days"] = max(1, (end_date - start_dt).days)
            except Exception:
                sub["total_days"] = 30

        # Ensure `plan` (slug) and `plan_name` (display name) are always present
        if not sub.get("plan"):
            sub["plan"] = sub.get("plan_id", "starter")

        if not sub.get("plan_name"):
            sub["plan_name"] = _PLAN_DISPLAY_NAMES.get(sub["plan"], sub["plan"].title() + " Plan")

        return sub


    async def get_payment_history(self, tenant_id: str) -> dict:
        # Fetch ALL payments for the tenant (setup, renewal, subscription).
        # Do NOT filter by payment_type — all transaction types belong in history.
        payments = await self.payment_repo.list_for_tenant(tenant_id)
        return {"payments": payments, "count": len(payments)}

    async def create(self, tenant_id: str, plan_id: str, payment_id: str) -> dict:
        """Create a new subscription after a successful payment.

        Also updates the parent tenant document with quick-status subscription
        fields so dashboards and Flutter app can read subscription info without
        an extra collection join.
        """
        plan = await self.plan_repo.get(plan_id)
        if not plan:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found"
            )

        now = datetime.now(timezone.utc)
        duration_days = 15 if plan_id == "trial" else (30 * plan.get("duration_months", 1))
        end_date = now + timedelta(days=duration_days)
        is_trial = plan_id == "trial"
        sub_id = f"sub_{tenant_id}_{int(now.timestamp())}"

        sub_doc = {
            "subscription_id": sub_id,
            "tenant_id": tenant_id,
            "plan_id": plan_id,
            "plan": plan_id,
            "plan_name": plan["name"],
            "amount": plan["price"],
            "status": SubscriptionStatus.ACTIVE,
            "start_date": now.isoformat(),
            "end_date": end_date.isoformat(),
            "last_payment_date": now.isoformat(),
            "payment_id": payment_id,
            "is_trial": is_trial,
            "created_at": now.isoformat(),
        }
        await self.sub_repo.create(sub_doc)

        # ── Sync tenant quick-status fields ───────────────────────────────
        if self.tenant_repo:
            delta_days = (end_date - now).days
            if is_trial:
                sub_status = "trial" if delta_days > 3 else "trial_expiring"
            else:
                sub_status = "active" if delta_days > 7 else "expiring_soon"

            tenant_updates = {
                "active_subscription_id": sub_id,
                "active_plan_id": plan_id,
                "active_plan_name": plan["name"],
                "subscription_start_date": now.isoformat(),
                "subscription_end_date": end_date.isoformat(),
                "subscription_status": sub_status,
                "subscription_amount": plan["price"],
                "is_trial": is_trial,
            }
            await self.tenant_repo.update(tenant_id, tenant_updates)
            logger.info(
                "Tenant %s quick-status updated → plan=%s status=%s ends=%s",
                tenant_id, plan_id, sub_status, end_date.date(),
            )

        return {
            "success": True,
            "subscription": sub_doc,
            "message": "Subscription created successfully",
        }

    async def get_plans(self) -> dict:
        plans = await self.plan_repo.list_active()
        return {"plans": plans}
