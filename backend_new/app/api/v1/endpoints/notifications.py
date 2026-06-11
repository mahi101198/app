"""
app/api/v1/endpoints/notifications.py
--------------------------------------
Notification endpoints — payment confirmation emails, etc.
Email is sent via Firebase Extensions or a transactional email
service (e.g. Resend). This endpoint acts as a thin dispatcher
so the frontend never needs direct access to email credentials.
"""
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, EmailStr
from typing import Optional
import httpx
import os

from app.core.security import get_current_user

router = APIRouter()

RESEND_API_KEY = os.getenv("RESEND_API_KEY", "")
FROM_EMAIL = os.getenv("EMAIL_FROM", "noreply@dairybook.app")


class BillingAddress(BaseModel):
    address_line1: Optional[str] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pincode: Optional[str] = None
    gstin: Optional[str] = None


class PaymentEmailPayload(BaseModel):
    to: EmailStr
    dairy_name: str
    owner_name: Optional[str] = None
    payment_id: str
    order_id: Optional[str] = None
    amount: float
    plan_name: Optional[str] = None
    payment_type: str  # 'setup_fee' | 'subscription'
    payment_date: Optional[str] = None
    billing_address: Optional[BillingAddress] = None


async def _send_via_resend(payload: PaymentEmailPayload):
    """Fire-and-forget email via Resend API."""
    if not RESEND_API_KEY:
        return  # silently skip if not configured

    subject = (
        f"DairyBook — Setup fee confirmed for {payload.dairy_name}"
        if payload.payment_type == "setup_fee"
        else f"DairyBook — Subscription renewed for {payload.dairy_name}"
    )
    body_lines = [
        f"<h2>Payment Confirmed ✅</h2>",
        f"<p>Hi {payload.owner_name or 'there'},</p>",
        f"<p>We have received your payment of <strong>₹{int(payload.amount)}</strong>.</p>",
        f"<ul>",
        f"  <li><strong>Payment ID:</strong> {payload.payment_id}</li>",
    ]
    if payload.order_id:
        body_lines.append(f"  <li><strong>Order ID:</strong> {payload.order_id}</li>")
    if payload.payment_date:
        body_lines.append(f"  <li><strong>Date:</strong> {payload.payment_date}</li>")
    body_lines += ["</ul>", "<p>Thank you for using DairyBook!</p>"]

    async with httpx.AsyncClient() as client:
        await client.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {RESEND_API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "from": FROM_EMAIL,
                "to": [payload.to],
                "subject": subject,
                "html": "\n".join(body_lines),
            },
            timeout=10,
        )


@router.post("/payment-email", summary="Send payment confirmation email")
async def send_payment_email(
    payload: PaymentEmailPayload,
    background_tasks: BackgroundTasks,
    _user: dict = Depends(get_current_user),
):
    """
    Dispatches a payment confirmation email in the background.
    Returns immediately — email delivery is best-effort.
    """
    background_tasks.add_task(_send_via_resend, payload)
    return {"status": "queued", "to": payload.to}
