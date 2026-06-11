"""
app/services/super_admin_service.py
-------------------------------------
Business logic for super admin operations.
Note: Firestore does not support full-text search or regex.
Search filtering is done in Python after fetching all tenants.
"""
import logging
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, status

import razorpay
from app.core.config import settings
from app.repositories.tenant_repository import TenantRepository
from app.repositories.subscription_repository import SubscriptionRepository
from app.repositories.payment_repository import PaymentRepository
from app.repositories.user_repository import UserRepository
from app.repositories.plan_repository import PlanRepository
from app.repositories.dispute_repository import DisputeRepository
from app.repositories.collection_repository import CollectionRepository
from app.models.enums import UserRole, TenantStatus
from app.schemas.super_admin import PlanCreateSchema, PlanUpdateSchema
from app.schemas.dispute import DisputeStatusUpdateSchema

import firebase_admin
from firebase_admin import auth as firebase_auth

logger = logging.getLogger(__name__)

_rz = razorpay.Client(auth=(settings.RAZORPAY_KEY_ID, settings.RAZORPAY_KEY_SECRET))


class SuperAdminService:
    def __init__(
        self,
        tenant_repo: TenantRepository,
        sub_repo: SubscriptionRepository,
        payment_repo: PaymentRepository,
        user_repo: UserRepository,
        plan_repo: PlanRepository,
        dispute_repo: DisputeRepository = None,
        collection_repo: CollectionRepository = None,
    ):
        self.tenant_repo = tenant_repo
        self.sub_repo = sub_repo
        self.payment_repo = payment_repo
        self.user_repo = user_repo
        self.plan_repo = plan_repo
        self.dispute_repo = dispute_repo
        self.collection_repo = collection_repo

    async def get_stats(self) -> dict:
        total_tenants = await self.tenant_repo.count()
        active_tenants = await self.tenant_repo.count({"status": "active"})
        revenue_this_month = await self.payment_repo.revenue_this_month()

        week_ago = (datetime.now(timezone.utc) - timedelta(days=7)).isoformat()
        new_signups = await self.tenant_repo.count({"created_at_gte": week_ago})

        subs = await self.sub_repo.list_all()
        plan_counts = {}
        for s in subs:
            p = s.get("plan", "starter")
            plan_counts[p] = plan_counts.get(p, 0) + 1
        
        colors = {"starter": "#e2e8f0", "growth": "#22c55e", "enterprise": "#a855f7"}
        plan_dist = []
        for name, count in plan_counts.items():
            plan_dist.append({"name": name.title(), "value": count, "color": colors.get(name.lower(), "#94a3b8")})

        return {
            "total_tenants": total_tenants,
            "active_tenants": active_tenants,
            "revenue_this_month": revenue_this_month,
            "last_month_revenue": 0,
            "new_signups": new_signups,
            "plan_distribution": plan_dist
        }

    async def list_tenants(
        self, status_filter: str = None, search: str = None
    ) -> dict:
        filters = {}
        if status_filter:
            filters["status"] = status_filter

        tenants = await self.tenant_repo.list_all(filters)
        
        # Join latest subscription for each tenant
        subs_list = await self.sub_repo.list_all()
        subs_by_tenant = {}
        for sub in subs_list:
            tid = sub.get("tenant_id")
            if tid:
                if tid not in subs_by_tenant:
                    subs_by_tenant[tid] = sub
                else:
                    curr_date = subs_by_tenant[tid].get("created_at", "")
                    new_date = sub.get("created_at", "")
                    if new_date > curr_date:
                        subs_by_tenant[tid] = sub

        if search:
            q = search.lower()
            tenants = [
                t for t in tenants
                if q in t.get("dairy_name", "").lower()
                or q in t.get("owner_name", "").lower()
                or q in t.get("email", "").lower()
            ]
            
        for t in tenants:
            tid = t.get("tenant_id") or t.get("id")
            if tid and tid in subs_by_tenant:
                raw_sub = subs_by_tenant[tid]
                # Ensure plan_price is set, as some docs might use 'amount'
                if "plan_price" not in raw_sub:
                    raw_sub["plan_price"] = raw_sub.get("amount", 0)
                # Ensure plan is set
                if "plan" not in raw_sub:
                    raw_sub["plan"] = raw_sub.get("plan_id", "starter")
                t["subscriptions"] = [raw_sub]
            else:
                t["subscriptions"] = []

        return {"tenants": tenants, "count": len(tenants)}

    async def get_tenant_detail(self, tenant_id: str) -> dict:
        tenant = await self.tenant_repo.get(tenant_id)
        if not tenant:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
            )
        subscription = await self.sub_repo.get_latest_for_tenant(tenant_id)
        collectors_count = await self.user_repo.count_collectors_for_tenant(tenant_id)
        payment_history = await self.payment_repo.list_recent_for_tenant(tenant_id)
        return {
            "tenant": tenant,
            "subscription": subscription,
            "collectors_count": collectors_count,
            "payment_history": payment_history,
        }

    async def update_tenant_status(
        self, tenant_id: str, new_status: TenantStatus
    ) -> dict:
        modified = await self.tenant_repo.update(tenant_id, {"status": new_status.value})
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Tenant not found"
            )

        # Also update the latest subscription status
        subscription = await self.sub_repo.get_latest_for_tenant(tenant_id)
        if subscription:
            sub_id = subscription.get("subscription_id") or subscription.get("id")
            if sub_id:
                await self.sub_repo.update(sub_id, {"status": new_status.value})

        return {"success": True, "message": f"Tenant status updated to {new_status.value}"}

    async def list_subscriptions(self, status_filter: str = None) -> dict:
        """
        Return all subscriptions enriched with computed lifecycle fields
        and joined tenant info so the admin dashboard renders correctly.
        """
        raw_subs = await self.sub_repo.list_all()  # fetch all, filter in Python after enriching
        now = datetime.now(timezone.utc)
        enriched = []

        for sub in raw_subs:
            # ── Compute days_remaining & total_days ───────────────────────────
            try:
                end_str = (sub.get("end_date") or "").replace("Z", "+00:00")
                end_date = datetime.fromisoformat(end_str)
                if end_date.tzinfo is None:
                    end_date = end_date.replace(tzinfo=timezone.utc)
            except Exception:
                end_date = now  # treat as expired

            delta_days = (end_date - now).days
            days_remaining = max(0, delta_days)
            days_since_expiry = max(0, -delta_days)

            # total_days — derive from start→end if not stored
            if sub.get("total_days"):
                total_days = sub["total_days"]
            else:
                try:
                    start_str = (sub.get("start_date") or sub.get("end_date") or "").replace("Z", "+00:00")
                    start_dt = datetime.fromisoformat(start_str)
                    if start_dt.tzinfo is None:
                        start_dt = start_dt.replace(tzinfo=timezone.utc)
                    total_days = max(1, (end_date - start_dt).days)
                except Exception:
                    total_days = 30

            # ── Lifecycle status ──────────────────────────────────────────────
            is_trial = sub.get("is_trial", False)
            stored_status = sub.get("status", "")
            
            if stored_status in ["suspended", "update_software"]:
                computed_status = stored_status
            elif delta_days > 0:
                if is_trial:
                    computed_status = "trial" if days_remaining > 3 else "trial_expiring"
                else:
                    computed_status = "active" if days_remaining > 7 else "expiring_soon"
            else:
                computed_status = "grace" if days_since_expiry <= 2 else "expired"

            # ── Normalise plan slug ───────────────────────────────────────────
            plan_slug = sub.get("plan") or sub.get("plan_id") or "starter"

            # ── Join tenant info ──────────────────────────────────────────────
            tenant_info = None
            tenant_id = sub.get("tenant_id")
            if tenant_id:
                try:
                    tenant_doc = await self.tenant_repo.get(tenant_id)
                    if tenant_doc:
                        tenant_info = {
                            "dairy_name": tenant_doc.get("dairy_name") or tenant_doc.get("name", "—"),
                            "city": tenant_doc.get("city", ""),
                            "state": tenant_doc.get("state", ""),
                        }
                except Exception:
                    pass

            sub_id = sub.get("subscription_id") or sub.get("id") or ""

            enriched_sub = {
                **sub,
                "id": sub_id,                                         # frontend key prop
                "plan": plan_slug,
                "plan_price": sub.get("plan_price") or sub.get("amount") or 0,
                "status": computed_status,
                "days_remaining": days_remaining,
                "total_days": total_days,
                "current_period_start": sub.get("current_period_start") or sub.get("start_date"),
                "current_period_end": sub.get("current_period_end") or sub.get("end_date"),
                "tenant": tenant_info,
            }
            enriched.append(enriched_sub)

        # Apply status filter AFTER computing enriched status
        if status_filter:
            enriched = [s for s in enriched if s["status"] == status_filter]

        return {"subscriptions": enriched, "count": len(enriched)}

    async def get_revenue(self) -> dict:
        import asyncio
        from google.cloud.firestore_v1.base_query import FieldFilter
        from datetime import datetime, timezone, timedelta

        # Define concurrent fetch tasks
        async def fetch_subs():
            subs = {}
            async for sdoc in self.sub_repo.col.stream():
                sdata = sdoc.to_dict()
                tid = sdata.get("tenant_id")
                if tid:
                    subs[tid] = sdata.get("plan") or sdata.get("plan_id") or "starter"
            return subs

        async def fetch_payments():
            payments = []
            async for pdoc in self.payment_repo.col.where(filter=FieldFilter("status", "==", "success")).stream():
                payments.append(pdoc.to_dict())
            return payments

        # 1. Fetch both subscriptions and payments concurrently (2 parallel network calls)
        tenant_plans, all_payments = await asyncio.gather(fetch_subs(), fetch_payments())

        # 2. Setup dates for comparisons
        now = datetime.now(timezone.utc)
        first_this = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        if first_this.month == 1:
            first_last = first_this.replace(year=first_this.year - 1, month=12)
        else:
            first_last = first_this.replace(month=first_this.month - 1)
        
        six_months_ago = (now - timedelta(days=30 * 6)).isoformat()
        
        total_revenue = 0
        monthly_revenue = 0
        last_month_revenue = 0
        total_transactions = 0
        
        plan_map = {}
        monthly_map = {}

        # 3. Process the payments in memory
        for data in all_payments:
            amount = data.get("amount", 0)
            created_at = data.get("created_at", "")
            tenant_id = data.get("tenant_id", "")
            
            total_revenue += amount
            total_transactions += 1

            # Monthly revenue checks
            if created_at >= first_this.isoformat():
                monthly_revenue += amount
            elif created_at >= first_last.isoformat() and created_at < first_this.isoformat():
                last_month_revenue += amount

            # Plan breakdown aggregation
            plan = data.get("plan_id") or tenant_plans.get(tenant_id) or "starter"
            if plan not in plan_map:
                plan_map[plan] = {"plan": plan, "revenue": 0, "count": 0}
            plan_map[plan]["revenue"] += amount
            plan_map[plan]["count"] += 1

            # Monthly chart data (last 6 months)
            if created_at >= six_months_ago:
                month = created_at[:7]  # "YYYY-MM"
                if month not in monthly_map:
                    monthly_map[month] = {"month": month, "revenue": 0, "transactions": 0}
                monthly_map[month]["revenue"] += amount
                monthly_map[month]["transactions"] += 1

        # Format final lists
        plan_breakdown = list(plan_map.values())
        monthly_data = sorted(monthly_map.values(), key=lambda x: x["month"])
        avg_transaction = (total_revenue // total_transactions) if total_transactions else 0

        return {
            "totalRevenue": total_revenue,
            "monthlyRevenue": monthly_revenue,
            "lastMonthRevenue": last_month_revenue,
            "totalTransactions": total_transactions,
            "avgTransactionValue": avg_transaction,
            "monthlyData": monthly_data,
            "planBreakdown": plan_breakdown,
        }


    # ── Plan management ───────────────────────────────────────────────────────

    async def list_plans(self) -> dict:
        plans = await self.plan_repo.list_all()
        return {"plans": plans}

    async def create_plan(self, data: PlanCreateSchema) -> dict:
        """Create a new plan and auto-register it in Razorpay."""
        plan_doc = data.model_dump()
        plan_doc["created_at"] = datetime.now(timezone.utc).isoformat()
        plan_doc["version"] = 1
        plan_doc["period"] = "monthly"
        plan_doc["interval"] = 1

        # Create corresponding Razorpay plan
        try:
            rz_plan = _rz.plan.create({
                "period": "monthly",
                "interval": 1,
                "item": {
                    "name": data.name,
                    "amount": int(data.price) * 100,  # paise
                    "currency": "INR",
                    "description": f"{data.name} – monthly auto-pay",
                },
                "notes": {"plan_id": data.plan_id, "version": "1"},
            })
            plan_doc["razorpay_plan_id"] = rz_plan["id"]
            logger.info("Razorpay plan created for new plan %s: %s", data.plan_id, rz_plan["id"])
        except Exception as exc:
            logger.error("Razorpay plan creation failed for %s: %s", data.plan_id, repr(exc))
            plan_doc["razorpay_plan_id"] = ""  # allow creation, can sync later

        await self.plan_repo.create(plan_doc)
        return {"success": True, "plan": plan_doc}

    async def update_plan(self, plan_id: str, data: PlanUpdateSchema) -> dict:
        """
        Update plan metadata. If the price changes, create a NEW Razorpay plan
        (Razorpay plans are immutable — never modify an existing one).
        """
        updates = data.model_dump(exclude_none=True)
        if not updates:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST, detail="No fields to update"
            )

        # If price is changing, we need a new Razorpay plan
        if "price" in updates:
            existing = await self.plan_repo.get(plan_id)
            if not existing:
                raise HTTPException(
                    status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found"
                )
            old_price = int(existing.get("price", 0))
            new_price = int(updates["price"])
            old_version = int(existing.get("version", 1))

            if new_price != old_price:
                new_version = old_version + 1
                plan_name = updates.get("name") or existing.get("name", plan_id.title() + " Plan")

                # Create new Razorpay plan with updated price
                try:
                    rz_plan = _rz.plan.create({
                        "period": "monthly",
                        "interval": 1,
                        "item": {
                            "name": f"{plan_name} v{new_version}",
                            "amount": new_price * 100,
                            "currency": "INR",
                            "description": f"{plan_name} – monthly auto-pay (updated)",
                        },
                        "notes": {"plan_id": plan_id, "version": str(new_version)},
                    })
                    updates["razorpay_plan_id"] = rz_plan["id"]
                    logger.info(
                        "New Razorpay plan %s for %s v%d @₹%d",
                        rz_plan["id"], plan_id, new_version, new_price,
                    )
                except Exception as exc:
                    logger.error("Razorpay plan creation failed: %s", repr(exc))
                    raise HTTPException(
                        status_code=status.HTTP_502_BAD_GATEWAY,
                        detail=f"Failed to create Razorpay plan: {repr(exc)}",
                    )

                # Archive old plan info
                updates["version"] = new_version
                updates[f"price_history_v{old_version}"] = {
                    "version": old_version,
                    "price": old_price,
                    "razorpay_plan_id": existing.get("razorpay_plan_id", ""),
                    "archived_at": datetime.now(timezone.utc).isoformat(),
                }

        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        modified = await self.plan_repo.update(plan_id, updates)
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Plan not found"
            )
        # Fetch and return the updated plan
        updated_plan = await self.plan_repo.get(plan_id)
        return {"success": True, "message": "Plan updated successfully", "plan": updated_plan}


    # ── Users ─────────────────────────────────────────────────────────────────

    async def list_users(
        self,
        search: str = None,
        tenant_id: str = None,
        status: str = None,
        role: str = None,
    ) -> dict:
        """
        List all platform users: super_admin, dairy_admin, collector, customer.
        Joins each user with their tenant record (dairy_name, city, status).
        Supports filtering by role, tenant_id, tenant status, and free-text search.
        """
        from google.cloud.firestore_v1.base_query import FieldFilter

        # Roles to fetch — all four unless a specific one is requested
        if role and role != "all":
            roles_to_fetch = [role]
        else:
            roles_to_fetch = [
                UserRole.SUPER_ADMIN.value,
                UserRole.DAIRY_ADMIN.value,
                UserRole.COLLECTOR.value,
                UserRole.CUSTOMER.value,
            ]

        users = []
        for r in roles_to_fetch:
            docs = (
                self.user_repo.col
                .where(filter=FieldFilter("role", "==", r))
                .stream()
            )
            async for doc in docs:
                users.append(doc.to_dict())

        # Join tenant info for all roles that have a tenant_id
        enriched = []
        for u in users:
            uid = u.get("uid") or u.get("id") or ""
            # Normalise name — stored as 'name', 'display_name', or 'full_name'
            name = u.get("name") or u.get("display_name") or u.get("full_name") or ""
            tid = u.get("tenant_id", "")
            tenant_info = None
            if tid:
                try:
                    tenant_doc = await self.tenant_repo.get(tid)
                    if tenant_doc:
                        tenant_info = {
                            "dairy_name": tenant_doc.get("dairy_name") or tenant_doc.get("name", "—"),
                            "city": tenant_doc.get("city", ""),
                            "state": tenant_doc.get("state", ""),
                            "status": tenant_doc.get("status", ""),
                        }
                except Exception:
                    pass
            enriched.append({
                **u,
                "id": uid,
                "full_name": name,
                "tenant_id": tid,
                "tenant": tenant_info,
            })

        # Apply filters in Python
        if tenant_id:
            enriched = [u for u in enriched if u.get("tenant_id") == tenant_id]
        if status:
            enriched = [u for u in enriched if (u.get("tenant") or {}).get("status") == status]
        if search:
            q = search.lower()
            enriched = [
                u for u in enriched
                if q in (u.get("full_name") or "").lower()
                or q in (u.get("email") or "").lower()
                or q in ((u.get("tenant") or {}).get("dairy_name") or "").lower()
            ]

        return {"users": enriched, "count": len(enriched)}

    # ── Platform Health ───────────────────────────────────────────────────────

    async def get_platform_health(self) -> dict:
        total_tenants = await self.tenant_repo.count()
        active_tenants = await self.tenant_repo.count({"status": "active"})
        suspended_tenants = await self.tenant_repo.count({"status": "suspended"})
        active_subscriptions = await self.sub_repo.count_active()
        total_revenue = await self.payment_repo.total_revenue()
        revenue_this_month = await self.payment_repo.revenue_this_month()

        return {
            "total_tenants": total_tenants,
            "active_tenants": active_tenants,
            "suspended_tenants": suspended_tenants,
            "active_subscriptions": active_subscriptions,
            "total_revenue": total_revenue,
            "revenue_this_month": revenue_this_month,
            "uptime": "99.9%",
        }

    # ── Billing Disputes ──────────────────────────────────────────────────────

    async def list_disputes(self, status_filter: str = None) -> dict:
        if not self.dispute_repo:
            return {"disputes": [], "count": 0}
        disputes = await self.dispute_repo.list_all(status_filter)
        return {"disputes": disputes, "count": len(disputes)}

    async def update_dispute(
        self, dispute_id: str, data: DisputeStatusUpdateSchema
    ) -> dict:
        if not self.dispute_repo:
            raise HTTPException(status_code=500, detail="Dispute repository not configured")
        updates = {"status": data.status}
        if data.admin_notes:
            updates["admin_notes"] = data.admin_notes
        modified = await self.dispute_repo.update(dispute_id, updates)
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Dispute not found"
            )
        return {"success": True, "message": f"Dispute updated to {data.status}"}

    # ── Subscription Admin Actions ────────────────────────────────────────────

    async def extend_subscription(self, sub_id: str, days: int) -> dict:
        snap = await self.sub_repo.col.document(sub_id).get()
        if not snap.exists:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found"
            )
        sub = snap.to_dict()
        current_end = sub.get("current_period_end", datetime.now(timezone.utc).isoformat())
        try:
            end_dt = datetime.fromisoformat(current_end.replace("Z", "+00:00"))
        except Exception:
            end_dt = datetime.now(timezone.utc)
        new_end = (end_dt + timedelta(days=days)).isoformat()
        await self.sub_repo.update(sub_id, {
            "current_period_end": new_end,
            "days_remaining": sub.get("days_remaining", 0) + days,
        })
        return {"success": True, "message": f"Subscription extended by {days} days", "new_end": new_end}

    async def update_subscription_plan(self, sub_id: str, plan: str) -> dict:
        modified = await self.sub_repo.update(sub_id, {"plan": plan})
        if modified == 0:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Subscription not found"
            )
        return {"success": True, "message": f"Subscription plan updated to {plan}"}

    # ── Collector Delete ──────────────────────────────────────────────────────

    async def delete_collector(self, uid: str) -> dict:
        """Delete collector from Firestore and Firebase Auth."""
        user = await self.user_repo.get_by_uid(uid)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Collector not found"
            )
        # Delete from Firebase Auth
        try:
            firebase_auth.delete_user(uid)
        except Exception as exc:
            logger.warning("Firebase delete failed for uid=%s: %s", uid, exc)
        # Delete from Firestore
        await self.user_repo.col.document(uid).delete()
        return {"success": True, "message": "Collector deleted successfully"}
