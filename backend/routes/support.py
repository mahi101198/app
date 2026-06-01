from fastapi import APIRouter, HTTPException
from models import SupportTicketCreate
from database import support_tickets_collection
from datetime import datetime, timezone
import uuid
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.post("/create-ticket")
async def create_support_ticket(ticket_data: SupportTicketCreate, tenant_id: str):
    """Create a new support ticket"""
    try:
        ticket_doc = {
            "ticket_id": str(uuid.uuid4()),
            "tenant_id": tenant_id,
            "subject": ticket_data.subject,
            "message": ticket_data.message,
            "status": "open",
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await support_tickets_collection.insert_one(ticket_doc)
        
        return {
            "success": True,
            "ticket_id": ticket_doc['ticket_id'],
            "message": "Support ticket created successfully"
        }
    except Exception as e:
        logger.error(f"Error creating ticket: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tickets/{tenant_id}")
async def get_tickets(tenant_id: str):
    """Get all support tickets for a tenant"""
    tickets = await support_tickets_collection.find(
        {"tenant_id": tenant_id},
        {"_id": 0},
        sort=[("created_at", -1)]
    ).to_list(100)
    
    return {"tickets": tickets, "count": len(tickets)}