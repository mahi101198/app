"""
app/services/support_service.py
---------------------------------
Business logic for support tickets.
"""
import uuid
import logging
from datetime import datetime, timezone
from fastapi import HTTPException, status

from app.repositories.support_repository import SupportRepository
from app.schemas.support import SupportTicketCreateSchema

logger = logging.getLogger(__name__)


class SupportService:
    def __init__(self, support_repo: SupportRepository):
        self.support_repo = support_repo

    async def create_ticket(
        self, tenant_id: str, data: SupportTicketCreateSchema
    ) -> dict:
        ticket_doc = {
            "ticket_id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "subject": data.subject,
            "message": data.message,
            "status": "open",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await self.support_repo.create(ticket_doc)
        return {
            "success": True,
            "ticket_id": ticket_doc["ticket_id"],
            "message": "Support ticket created successfully",
        }

    async def list_tickets(self, tenant_id: str) -> dict:
        tickets = await self.support_repo.list_for_tenant(tenant_id)
        return {"tickets": tickets, "count": len(tickets)}
