"""
app/api/v1/endpoints/support.py
---------------------------------
Support ticket endpoints + FAQ.
"""
from fastapi import APIRouter, Depends

from app.core.security import get_current_user, tenant_guard
from app.db.database import get_db
from app.repositories.support_repository import SupportRepository
from app.schemas.support import SupportTicketCreateSchema
from app.services.support_service import SupportService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> SupportService:
    return SupportService(SupportRepository(db))


@router.post("/create-ticket", summary="Create a support ticket")
async def create_ticket(
    tenant_id: str,
    data: SupportTicketCreateSchema,
    user: dict = Depends(get_current_user),
    service: SupportService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.create_ticket(tenant_id, data)


@router.get("/tickets/{tenant_id}", summary="List support tickets")
async def list_tickets(
    tenant_id: str,
    user: dict = Depends(get_current_user),
    service: SupportService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.list_tickets(tenant_id)


@router.get("/faq", summary="Get FAQ items")
async def get_faq():
    """Returns a static FAQ list — can be made dynamic later via Firestore."""
    faqs = [
        {"id": "1", "question": "How do I add a collector?", "answer": "Go to Collectors → Add Collector and fill in the details. Login credentials will be sent to the collector's email.", "category": "Collectors"},
        {"id": "2", "question": "How do I renew my subscription?", "answer": "Go to Subscription → Renew Plan. Choose your desired plan and complete payment via Razorpay.", "category": "Subscription"},
        {"id": "3", "question": "Can I have multiple collectors?", "answer": "Yes! You can add as many collectors as your plan allows. Check your plan limits in the Subscription section.", "category": "Collectors"},
        {"id": "4", "question": "How does milk collection data sync?", "answer": "Collectors record data via the Android app in real-time. All data syncs instantly to your dashboard.", "category": "Data"},
        {"id": "5", "question": "How do I update my dairy profile?", "answer": "Go to Settings → Dairy Profile to update your dairy name, address, and other details.", "category": "Profile"},
        {"id": "6", "question": "What happens if my subscription expires?", "answer": "After expiry, collectors will lose app access. You have a 7-day grace period to renew before data becomes inaccessible.", "category": "Subscription"},
        {"id": "7", "question": "How do I contact support?", "answer": "Use the 'Create Support Ticket' form in the Help section. We respond within 24 hours.", "category": "Support"},
    ]
    return {"faqs": faqs, "count": len(faqs)}
