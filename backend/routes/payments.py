from fastapi import APIRouter, HTTPException, Request
from models import PaymentCreate, PaymentStatus
from database import payments_collection, subscriptions_collection
from datetime import datetime, timezone
import uuid
import razorpay
import os
import logging
import hmac
import hashlib

router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize Razorpay client
razorpay_key_id = os.environ.get('RAZORPAY_KEY_ID', 'test_key')
razorpay_key_secret = os.environ.get('RAZORPAY_KEY_SECRET', 'test_secret')
razorpay_client = razorpay.Client(auth=(razorpay_key_id, razorpay_key_secret))

@router.post("/create-order")
async def create_payment_order(payment_data: PaymentCreate):
    """Create a Razorpay order for payment"""
    try:
        # Create Razorpay order
        order_data = {
            "amount": payment_data.amount * 100,  # Convert to paise
            "currency": "INR",
            "receipt": f"{payment_data.payment_type}_{payment_data.tenant_id}_{uuid.uuid4().hex[:8]}",
            "payment_capture": 1
        }
        
        razorpay_order = razorpay_client.order.create(data=order_data)
        
        # Store payment record
        payment_doc = {
            "payment_id": str(uuid.uuid4()),
            "tenant_id": payment_data.tenant_id,
            "order_id": razorpay_order['id'],
            "amount": payment_data.amount,
            "status": PaymentStatus.PENDING,
            "payment_type": payment_data.payment_type,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        
        await payments_collection.insert_one(payment_doc)
        
        return {
            "success": True,
            "order_id": razorpay_order['id'],
            "amount": razorpay_order['amount'],
            "currency": razorpay_order['currency'],
            "key_id": razorpay_key_id
        }
    except Exception as e:
        logger.error(f"Error creating order: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create order: {str(e)}")

@router.post("/verify")
async def verify_payment(order_id: str, payment_id: str, signature: str):
    """Verify Razorpay payment signature"""
    try:
        # Verify signature
        generated_signature = hmac.new(
            razorpay_key_secret.encode(),
            f"{order_id}|{payment_id}".encode(),
            hashlib.sha256
        ).hexdigest()
        
        if generated_signature != signature:
            raise HTTPException(status_code=400, detail="Invalid payment signature")
        
        # Update payment status
        result = await payments_collection.update_one(
            {"order_id": order_id},
            {
                "$set": {
                    "status": PaymentStatus.SUCCESS,
                    "razorpay_payment_id": payment_id,
                    "razorpay_signature": signature
                }
            }
        )
        
        if result.modified_count == 0:
            raise HTTPException(status_code=404, detail="Payment record not found")
        
        # Get payment details
        payment = await payments_collection.find_one({"order_id": order_id}, {"_id": 0})
        
        return {
            "success": True,
            "payment": payment,
            "message": "Payment verified successfully"
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error verifying payment: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/webhook")
async def payment_webhook(request: Request):
    """Handle Razorpay webhooks"""
    try:
        payload = await request.body()
        signature = request.headers.get('X-Razorpay-Signature', '')
        
        # Verify webhook signature
        webhook_secret = os.environ.get('RAZORPAY_WEBHOOK_SECRET', '')
        if webhook_secret:
            expected_signature = hmac.new(
                webhook_secret.encode(),
                payload,
                hashlib.sha256
            ).hexdigest()
            
            if signature != expected_signature:
                raise HTTPException(status_code=400, detail="Invalid webhook signature")
        
        # Process webhook event
        logger.info(f"Webhook received: {payload.decode()}")
        
        return {"status": "processed"}
    except Exception as e:
        logger.error(f"Webhook error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))