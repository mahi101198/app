"""
app/repositories/collection_repository.py
------------------------------------------
Firestore operations for the `milk_collections` collection.
Document ID = {collector_uid}_{date}_{session} (composite, deterministic).
"""
from datetime import datetime, timezone, timedelta
from typing import Optional
from google.cloud import firestore


class CollectionRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.db = db

    def _get_col(self, tenant_id: str):
        return self.db.collection("tenants").document(tenant_id).collection("milk_collections")

    # ── Helpers ────────────────────────────────────────────────────────────────

    @staticmethod
    def _make_doc_id(collector_uid: str, date: str, session: str) -> str:
        return f"{collector_uid}_{date}_{session}"

    # ── CRUD ───────────────────────────────────────────────────────────────────

    async def upsert(
        self,
        tenant_id: str,
        collector_uid: str,
        date: str,
        session: str,
        litres: float,
        customers_served: int,
    ) -> dict:
        doc_id = self._make_doc_id(collector_uid, date, session)
        now = datetime.now(timezone.utc).isoformat()
        doc = {
            "id": doc_id,
            "tenant_id": tenant_id,
            "collector_uid": collector_uid,
            "collection_date": date,
            "session": session,
            "litres": litres,
            "customers_served": customers_served,
            "updated_at": now,
        }
        col = self._get_col(tenant_id)
        ref = col.document(doc_id)
        snap = await ref.get()
        if snap.exists:
            await ref.update({
                "litres": litres,
                "customers_served": customers_served,
                "updated_at": now,
            })
        else:
            doc["created_at"] = now
            await ref.set(doc)
        return doc

    async def get(self, tenant_id: str, collector_uid: str, date: str, session: str) -> Optional[dict]:
        doc_id = self._make_doc_id(collector_uid, date, session)
        col = self._get_col(tenant_id)
        snap = await col.document(doc_id).get()
        return snap.to_dict() if snap.exists else None

    async def list_for_tenant(
        self, tenant_id: str, from_date: Optional[str] = None, to_date: Optional[str] = None
    ) -> list:
        col = self._get_col(tenant_id)
        query = col
        if from_date:
            query = query.where(filter=firestore.FieldFilter("collection_date", ">=", from_date))
        if to_date:
            query = query.where(filter=firestore.FieldFilter("collection_date", "<=", to_date))
        if from_date or to_date:
            query = query.order_by("collection_date")
        docs = query.stream()
        return [doc.to_dict() async for doc in docs]

    async def list_for_collector(
        self, tenant_id: str, collector_uid: str, from_date: Optional[str] = None
    ) -> list:
        col = self._get_col(tenant_id)
        query = col.where(filter=firestore.FieldFilter("collector_uid", "==", collector_uid))
        if from_date:
            query = query.where(filter=firestore.FieldFilter("collection_date", ">=", from_date))
            query = query.order_by("collection_date")
        docs = query.stream()
        return [doc.to_dict() async for doc in docs]

    async def list_for_date(self, tenant_id: str, date: str) -> list:
        col = self._get_col(tenant_id)
        docs = (
            col
            .where(filter=firestore.FieldFilter("collection_date", "==", date))
            .stream()
        )
        return [doc.to_dict() async for doc in docs]

    async def list_last_n_days(self, tenant_id: str, days: int = 7) -> list:
        from_date = (datetime.now(timezone.utc) - timedelta(days=days - 1)).strftime("%Y-%m-%d")
        return await self.list_for_tenant(tenant_id, from_date=from_date)

