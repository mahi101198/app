from pydantic import BaseModel
from typing import List


class SupportTicketCreateSchema(BaseModel):
    subject: str
    message: str


class SupportTicketResponse(BaseModel):
    ticket_id: str
    tenant_id: str
    subject: str
    message: str
    status: str
    created_at: str
