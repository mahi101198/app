"""
app/repositories/support_repository.py
----------------------------------------
Firestore operations for the `support_tickets` collection.
Document ID = ticket_id (UUID).
"""
from google.cloud import firestore
from google.cloud.firestore_v1.base_query import FieldFilter
from typing import Optional


class SupportRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("support_tickets")

    async def create(self, ticket_doc: dict) -> dict:
        ticket_id = ticket_doc["ticket_id"]
        await self.col.document(ticket_id).set(ticket_doc)
        return ticket_doc

    async def list_for_tenant(self, tenant_id: str) -> list:
        docs = (
            self.col
            .where(filter=FieldFilter("tenant_id", "==", tenant_id))
            .order_by("created_at", direction=firestore.Query.DESCENDING)
            .stream()
        )
        return [doc.to_dict() async for doc in docs]

    async def get(self, ticket_id: str) -> Optional[dict]:
        doc = await self.col.document(ticket_id).get()
        return doc.to_dict() if doc.exists else None
