from pydantic import BaseModel, Field
from app.models.enums import PaymentType


class CreateOrderSchema(BaseModel):
    tenant_id: str
    amount: int = Field(..., ge=1, description="Amount in INR (minimum ₹1)")
    payment_type: PaymentType  # "setup" | "renewal"
    plan_id: str = ""


class CreateOrderResponse(BaseModel):
    success: bool
    order_id: str
    amount: int
    currency: str
    key_id: str


class VerifyPaymentSchema(BaseModel):
    order_id: str
    payment_id: str
    signature: str
    tenant_id: str
    payment_type: PaymentType


class VerifyPaymentResponse(BaseModel):
    success: bool
    message: str
    payment: dict


class VerifySubscriptionSchema(BaseModel):
    """Schema for verifying a Razorpay Subscription payment.

    Razorpay sends razorpay_payment_id, razorpay_subscription_id, and
    razorpay_signature in the checkout handler response.
    Signature = HMAC-SHA256(payment_id + "|" + subscription_id, secret).
    """
    tenant_id: str
    razorpay_payment_id: str
    razorpay_subscription_id: str
    razorpay_signature: str
    plan_id: str = ""
