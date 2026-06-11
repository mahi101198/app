"""
app/repositories/plan_repository.py
-------------------------------------
Firestore operations for the `plans` collection.
Document ID = plan_id.
"""
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from typing import Optional


class PlanRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("plans")

    async def get(self, plan_id: str) -> Optional[dict]:
        doc = await self.col.document(plan_id).get()
        return doc.to_dict() if doc.exists else None

    async def list_active(self) -> list:
        docs = self.col.where(filter=FieldFilter("is_active", "==", True)).stream()
        return [doc.to_dict() async for doc in docs]


    async def list_all(self) -> list:
        docs = self.col.stream()
        return [doc.to_dict() async for doc in docs]

    async def create(self, plan_doc: dict) -> dict:
        plan_id = plan_doc["plan_id"]
        await self.col.document(plan_id).set(plan_doc)
        return plan_doc

    async def update(self, plan_id: str, updates: dict) -> int:
        ref = self.col.document(plan_id)
        snap = await ref.get()
        if not snap.exists:
            return 0
        await ref.update(updates)
        return 1
