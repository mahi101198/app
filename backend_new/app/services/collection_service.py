"""
app/services/collection_service.py
-------------------------------------
Business logic for milk collection upsert, history, and chart data.
"""
import logging
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from fastapi import HTTPException, status

from app.repositories.collection_repository import CollectionRepository
from app.repositories.activity_repository import ActivityRepository
from app.repositories.audit_repository import AuditRepository

logger = logging.getLogger(__name__)


class CollectionService:
    def __init__(
        self,
        collection_repo: CollectionRepository,
        activity_repo: ActivityRepository,
        audit_repo: AuditRepository,
    ):
        self.collection_repo = collection_repo
        self.activity_repo = activity_repo
        self.audit_repo = audit_repo

    async def upsert(
        self,
        tenant_id: str,
        collector_uid: str,
        date: str,
        session: str,
        litres: float,
        customers_served: int,
        changed_by: str,
    ) -> dict:
        existing = await self.collection_repo.get(
            tenant_id, collector_uid, date, session
        )
        result = await self.collection_repo.upsert(
            tenant_id, collector_uid, date, session, litres, customers_served
        )
        await self.audit_repo.log(
            tenant_id=tenant_id,
            table_name="collector_collections",
            record_id=result["id"],
            action_type="update" if existing else "create",
            changed_by=changed_by,
            old_values=existing,
            new_values=result,
        )
        await self.activity_repo.log(
            tenant_id=tenant_id,
            activity_type="collection",
            title=f"Milk collected — {session} shift",
            detail=f"{litres}L by collector {collector_uid} on {date}",
            user_uid=collector_uid,
        )
        return {"success": True, "collection": result}

    async def get_history(self, tenant_id: str, collector_uid: str, days: int = 7) -> dict:
        from_date = (datetime.now(timezone.utc) - timedelta(days=days - 1)).strftime("%Y-%m-%d")
        records = await self.collection_repo.list_for_collector(tenant_id, collector_uid, from_date=from_date)

        # Group by date
        grouped: dict = defaultdict(lambda: {"litres": 0.0, "customers": 0})
        for r in records:
            d = r.get("collection_date", "")
            grouped[d]["litres"] += r.get("litres", 0)
            grouped[d]["customers"] += r.get("customers_served", 0)

        history = [
            {
                "date": datetime.strptime(d, "%Y-%m-%d").strftime("%d %b"),
                "litres": round(v["litres"], 1),
                "customers": v["customers"],
            }
            for d, v in sorted(grouped.items())
        ]
        return {"history": history}

    async def get_chart_data(self, tenant_id: str, days: int = 7) -> dict:
        records = await self.collection_repo.list_last_n_days(tenant_id, days)

        grouped: dict = defaultdict(lambda: {"litres": 0.0, "customers": 0})
        for r in records:
            d = r.get("collection_date", "")
            grouped[d]["litres"] += r.get("litres", 0)
            grouped[d]["customers"] += r.get("customers_served", 0)

        chart = [
            {
                "date": d,
                "litres": round(v["litres"], 1),
                "customers": v["customers"],
            }
            for d, v in sorted(grouped.items())
        ]
        return {"chart": chart}

    async def get_collectors_with_today(self, tenant_id: str, collectors: list) -> list:
        """Merge collector list with today's totals."""
        today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        today_records = await self.collection_repo.list_for_date(tenant_id, today)

        today_map: dict = defaultdict(float)
        for r in today_records:
            today_map[r.get("collector_uid", "")] += r.get("litres", 0)

        return [
            {**c, "todayCollection": round(today_map.get(c.get("uid", ""), 0), 1)}
            for c in collectors
        ]

    async def get_report(
        self, tenant_id: str, from_date: str, to_date: str
    ) -> list:
        records = await self.collection_repo.list_for_tenant(tenant_id, from_date, to_date)
        return [
            {
                "Date": r.get("collection_date"),
                "Session": r.get("session", "morning"),
                "Collector UID": r.get("collector_uid"),
                "Litres Collected": round(r.get("litres", 0), 2),
                "Customers Served": r.get("customers_served", 0),
            }
            for r in sorted(records, key=lambda x: x.get("collection_date", ""), reverse=True)
        ]
