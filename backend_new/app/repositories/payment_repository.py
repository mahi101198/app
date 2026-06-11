"""
app/repositories/payment_repository.py
----------------------------------------
Firestore operations for the `payments` collection.
Document ID = payment_id (UUID).
"""
from datetime import datetime, timezone, timedelta
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from typing import Optional


class PaymentRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("payments")

    async def get_by_order_id(self, order_id: str) -> Optional[dict]:
        docs = self.col.where(filter=FieldFilter("order_id", "==", order_id)).limit(1).stream()
        async for doc in docs:
            return doc.to_dict()
        return None

    async def create(self, payment_doc: dict) -> dict:
        payment_id = payment_doc["payment_id"]
        await self.col.document(payment_id).set(payment_doc)
        return payment_doc

    async def update_by_order_id(self, order_id: str, updates: dict) -> int:
        """Find the payment by order_id and update it."""
        docs = self.col.where(filter=FieldFilter("order_id", "==", order_id)).limit(1).stream()
        async for doc in docs:
            await self.col.document(doc.id).update(updates)
            return 1
        return 0

    async def list_for_tenant(
        self, tenant_id: str, payment_type: str = None
    ) -> list:
        query = self.col.where(filter=FieldFilter("tenant_id", "==", tenant_id))
        if payment_type:
            query = query.where(filter=FieldFilter("payment_type", "==", payment_type))
        query = query.order_by("created_at", direction=firestore.Query.DESCENDING)
        docs = query.stream()
        return [doc.to_dict() async for doc in docs]

    async def list_recent_for_tenant(self, tenant_id: str, limit: int = 10) -> list:
        docs = (
            self.col
            .where(filter=FieldFilter("tenant_id", "==", tenant_id))
            .where(filter=FieldFilter("status", "==", "success"))
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .limit(limit)
            .stream()
        )
        return [doc.to_dict() async for doc in docs]

    async def revenue_this_month(self) -> int:
        first_day = datetime.now(timezone.utc).replace(
            day=1, hour=0, minute=0, second=0, microsecond=0
        ).isoformat()
        docs = (
            self.col
            .where(filter=FieldFilter("status", "==", "success"))
            .where(filter=FieldFilter("created_at", ">=", first_day))
            .stream()
        )
        total = 0
        async for doc in docs:
            total += doc.to_dict().get("amount", 0)
        return total

    async def total_revenue(self) -> int:
        docs = self.col.where(filter=FieldFilter("status", "==", "success")).stream()
        total = 0
        async for doc in docs:
            total += doc.to_dict().get("amount", 0)
        return total

    async def revenue_last_month(self) -> int:
        now = datetime.now(timezone.utc)
        first_this = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        # Last month's first day
        if first_this.month == 1:
            first_last = first_this.replace(year=first_this.year - 1, month=12)
        else:
            first_last = first_this.replace(month=first_this.month - 1)
        docs = (
            self.col
            .where(filter=FieldFilter("status", "==", "success"))
            .where(filter=FieldFilter("created_at", ">=", first_last.isoformat()))
            .where(filter=FieldFilter("created_at", "<", first_this.isoformat()))
            .stream()
        )
        total = 0
        async for doc in docs:
            total += doc.to_dict().get("amount", 0)
        return total

    async def plan_breakdown(self, sub_repo) -> list:
        """
        Return [{plan, revenue, count}] by joining payments with subscriptions.
        """
        # Pre-fetch all active/latest subscriptions to avoid N+1 queries
        sub_docs = sub_repo.col.stream()
        tenant_plans = {}
        async for sdoc in sub_docs:
            sdata = sdoc.to_dict()
            tid = sdata.get("tenant_id")
            if tid:
                # Store the plan, assuming the latest is returned or we just need the tenant's plan
                tenant_plans[tid] = sdata.get("plan") or sdata.get("plan_id") or "starter"

        docs = self.col.where(filter=FieldFilter("status", "==", "success")).stream()
        plan_map: dict[str, dict] = {}
        
        async for doc in docs:
            data = doc.to_dict()
            tenant_id = data.get("tenant_id", "")
            amount = data.get("amount", 0)
            
            # Prefer plan_id stored on the payment itself (new behavior),
            # fallback to pre-fetched subscription data (old behavior).
            plan = data.get("plan_id") or tenant_plans.get(tenant_id) or "starter"
            
            if plan not in plan_map:
                plan_map[plan] = {"plan": plan, "revenue": 0, "count": 0}
            plan_map[plan]["revenue"] += amount
            plan_map[plan]["count"] += 1
            
        return list(plan_map.values())

    async def monthly_breakdown(self, months: int = 6) -> list:
        """
        Return list of {month: 'YYYY-MM', revenue: int, count: int}
        for the last `months` months.
        """
        since = (
            datetime.now(timezone.utc) - timedelta(days=30 * months)
        ).isoformat()
        docs = (
            self.col
            .where(filter=FieldFilter("status", "==", "success"))
            .where(filter=FieldFilter("created_at", ">=", since))
            .stream()
        )
        breakdown: dict[str, dict] = {}
        async for doc in docs:
            data = doc.to_dict()
            month = data.get("created_at", "")[:7]  # "YYYY-MM"
            if month not in breakdown:
                breakdown[month] = {"month": month, "revenue": 0, "count": 0}
            breakdown[month]["revenue"] += data.get("amount", 0)
            breakdown[month]["count"] += 1

        return sorted(breakdown.values(), key=lambda x: x["month"])
