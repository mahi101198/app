"""
app/repositories/subscription_repository.py
--------------------------------------------
Firestore operations for the `subscriptions` collection.
Document ID = subscription_id.
"""
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from typing import Optional
from app.models.enums import SubscriptionStatus


class SubscriptionRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("subscriptions")

    async def get_latest_for_tenant(self, tenant_id: str) -> Optional[dict]:
        """Return the most recent subscription for a tenant."""
        docs = (
            self.col
            .where(filter=FieldFilter("tenant_id", "==", tenant_id))
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .limit(1)
            .stream()
        )
        async for doc in docs:
            return doc.to_dict()
        return None

    async def create(self, sub_doc: dict) -> dict:
        sub_id = sub_doc["subscription_id"]
        await self.col.document(sub_id).set(sub_doc)
        return sub_doc

    async def update(self, subscription_id: str, updates: dict) -> int:
        ref = self.col.document(subscription_id)
        snap = await ref.get()
        if not snap.exists:
            return 0
        await ref.update(updates)
        return 1

    async def list_all(self, filters: dict = None) -> list:
        query = self.col
        if filters and "status" in filters:
            query = query.where(filter=FieldFilter("status", "==", filters["status"]))
        docs = query.stream()
        return [doc.to_dict() async for doc in docs]

    async def count_active(self) -> int:
        docs = (
            self.col
            .where(filter=FieldFilter("status", "==", SubscriptionStatus.ACTIVE.value))
            .stream()
        )
        count = 0
        async for _ in docs:
            count += 1
        return count

    async def update_razorpay_sub(self, tenant_id: str, updates: dict) -> int:
        """Find latest subscription for tenant and patch Razorpay metadata."""
        sub = await self.get_latest_for_tenant(tenant_id)
        if not sub:
            return 0
        return await self.update(sub["subscription_id"], updates)
