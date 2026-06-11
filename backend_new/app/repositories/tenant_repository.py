"""
app/repositories/tenant_repository.py
---------------------------------------
Firestore operations for the `tenants` collection.
Document ID = tenant_id.
"""
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from typing import Optional


class TenantRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("tenants")

    async def get(self, tenant_id: str) -> Optional[dict]:
        doc = await self.col.document(tenant_id).get()
        return doc.to_dict() if doc.exists else None

    # Alias used by auth endpoints
    async def get_by_id(self, tenant_id: str) -> Optional[dict]:
        return await self.get(tenant_id)

    async def create(self, tenant_doc: dict) -> dict:
        tenant_id = tenant_doc["tenant_id"]
        await self.col.document(tenant_id).set(tenant_doc)
        return tenant_doc

    async def update(self, tenant_id: str, updates: dict) -> int:
        ref = self.col.document(tenant_id)
        snap = await ref.get()
        if not snap.exists:
            return 0
        await ref.update(updates)
        return 1

    async def list_all(self, filters: dict = None) -> list:
        """
        Supported filters keys:
          - status: str  → where("status", "==", value)
          - created_at_gte: ISO str → where("created_at", ">=", value)
        Text search is NOT supported by Firestore — do it in Python after fetch.
        """
        query = self.col
        if filters:
            if "status" in filters:
                query = query.where(filter=FieldFilter("status", "==", filters["status"]))
            if "created_at_gte" in filters:
                query = query.where(filter=FieldFilter("created_at", ">=", filters["created_at_gte"]))
        docs = query.stream()
        return [doc.to_dict() async for doc in docs]

    async def count(self, filters: dict = None) -> int:
        docs = await self.list_all(filters)
        return len(docs)

    async def exists(self, tenant_id: str) -> bool:
        snap = await self.col.document(tenant_id).get()
        return snap.exists
