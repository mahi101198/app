"""
Tenant-scoped audit logs compatible with the Flutter AuditService schema.
"""
import json
import uuid
from datetime import datetime, timezone
from typing import Any

from google.cloud import firestore


class AuditRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.db = db

    def _collection(self, tenant_id: str):
        return (
            self.db.collection("tenants")
            .document(tenant_id)
            .collection("audit_logs")
        )

    async def log(
        self,
        *,
        tenant_id: str,
        table_name: str,
        record_id: str,
        action_type: str,
        changed_by: str,
        old_values: dict[str, Any] | None = None,
        new_values: dict[str, Any] | None = None,
        device_id: str = "web-api",
    ) -> dict:
        log_id = str(uuid.uuid4())
        document = {
            "id": log_id,
            "table_name": table_name,
            "record_id": record_id,
            "action_type": action_type,
            "old_values": json.dumps(old_values or {}, default=str),
            "new_values": json.dumps(new_values or {}, default=str),
            "changed_by": changed_by,
            "changed_at": datetime.now(timezone.utc).isoformat(),
            "device_id": device_id,
        }
        await self._collection(tenant_id).document(log_id).set(document)
        return document
