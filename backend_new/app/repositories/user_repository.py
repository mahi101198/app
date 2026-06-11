"""
app/repositories/user_repository.py
------------------------------------
Firestore operations for the `auth_users` collection.
Document ID = uid for fast lookups.
"""
from google.cloud import firestore
from app.models.enums import UserRole
from typing import Optional


class UserRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("auth_users")

    async def get_by_uid(self, uid: str) -> Optional[dict]:
        doc = await self.col.document(uid).get()
        return doc.to_dict() if doc.exists else None

    async def get_by_email(self, email: str) -> Optional[dict]:
        docs = (
            self.col
            .where(filter=firestore.FieldFilter("email", "==", email))
            .limit(1)
            .stream()
        )
        async for doc in docs:
            return doc.to_dict()
        return None

    async def create(self, user_doc: dict) -> dict:
        uid = user_doc["uid"]
        await self.col.document(uid).set(user_doc)
        return user_doc

    async def update(self, uid: str, updates: dict) -> int:
        ref = self.col.document(uid)
        snap = await ref.get()
        if not snap.exists:
            return 0
        await ref.update(updates)
        return 1

    async def list_collectors_for_tenant(self, tenant_id: str) -> list:
        docs = (
            self.col
            .where(filter=firestore.FieldFilter("tenant_id", "==", tenant_id))
            .where(filter=firestore.FieldFilter("role", "==", UserRole.COLLECTOR.value))
            .stream()
        )
        return [doc.to_dict() async for doc in docs]

    async def count_collectors_for_tenant(self, tenant_id: str) -> int:
        docs = (
            self.col
            .where(filter=firestore.FieldFilter("tenant_id", "==", tenant_id))
            .where(filter=firestore.FieldFilter("role", "==", UserRole.COLLECTOR.value))
            .stream()
        )
        count = 0
        async for _ in docs:
            count += 1
        return count

    async def count_active_collectors_for_tenant(self, tenant_id: str) -> int:
        docs = (
            self.col
            .where(filter=firestore.FieldFilter("tenant_id", "==", tenant_id))
            .where(filter=firestore.FieldFilter("role", "==", UserRole.COLLECTOR.value))
            .where(filter=firestore.FieldFilter("is_active", "==", True))
            .stream()
        )
        count = 0
        async for _ in docs:
            count += 1
        return count

    async def exists(self, uid: str) -> bool:
        snap = await self.col.document(uid).get()
        return snap.exists
