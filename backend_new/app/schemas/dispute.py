"""
app/schemas/dispute.py
-----------------------
Pydantic schemas for billing dispute endpoints.
"""
from pydantic import BaseModel, Field
from typing import Literal, Optional


class DisputeStatusUpdateSchema(BaseModel):
    status: Literal["open", "under_review", "resolved", "rejected"]
    admin_notes: Optional[str] = None
