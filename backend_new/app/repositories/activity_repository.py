"""
app/repositories/activity_repository.py
-----------------------------------------
Firestore operations for the `activity_logs` collection.
Document ID = auto-generated.
"""
import uuid
from datetime import datetime, timezone
from google.cloud import firestore


class ActivityRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.col = db.collection("activity_logs")

    async def log(
        self,
        tenant_id: str,
        activity_type: str,
        title: str,
        detail: str = "",
        user_uid: str = "",
    ) -> dict:
        doc_id = str(uuid.uuid4())
        now = datetime.now(timezone.utc).isoformat()
        doc = {
            "id": doc_id,
            "tenant_id": tenant_id,
            "activity_type": activity_type,
            "title": title,
            "detail": detail,
            "user_uid": user_uid,
            "created_at": now,
        }
        await self.col.document(doc_id).set(doc)
        return doc

    async def list_for_tenant(self, tenant_id: str, limit: int = 20) -> list:
        try:
            docs = (
                self.col
                .where(filter=firestore.FieldFilter("tenant_id", "==", tenant_id))
                .order_by("created_at", direction=firestore.Query.DESCENDING)
                .limit(limit)
                .stream()
            )
            return [doc.to_dict() async for doc in docs]
        except Exception:
            # Index may not be built yet — return empty list gracefully
            return []
