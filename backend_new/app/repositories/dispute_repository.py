"""
app/repositories/dispute_repository.py
----------------------------------------
Firestore operations for the `billing_disputes` collection.
"""
import uuid
from datetime import datetime, timezone
from typing import Optional
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter


class DisputeRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("billing_disputes")

    async def list_all(self, status_filter: Optional[str] = None) -> list:
        query = self.col
        if status_filter:
            query = query.where(filter=FieldFilter("status", "==", status_filter))
        docs = query.order_by("created_at", direction=firestore.Query.DESCENDING).stream()
        return [doc.to_dict() async for doc in docs]

    async def list_for_tenant(self, tenant_id: str) -> list:
        docs = (
            self.col
            .where(filter=FieldFilter("tenant_id", "==", tenant_id))
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .stream()
        )
        return [doc.to_dict() async for doc in docs]

    async def get(self, dispute_id: str) -> Optional[dict]:
        snap = await self.col.document(dispute_id).get()
        return snap.to_dict() if snap.exists else None

    async def create(self, doc: dict) -> dict:
        doc_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        doc["id"] = doc_id
        doc["created_at"] = now
        doc["updated_at"] = now
        await self.col.document(doc_id).set(doc)
        return doc

    async def update(self, dispute_id: str, updates: dict) -> int:
        ref = self.col.document(dispute_id)
        snap = await ref.get()
        if not snap.exists:
            return 0
        updates["updated_at"] = datetime.now(timezone.utc).isoformat()
        await ref.update(updates)
        return 1
