from fastapi import APIRouter, HTTPException
from models import Subscription, SubscriptionStatus, Plan
from database import subscriptions_collection, payments_collection, plans_collection
from datetime import datetime, timezone, timedelta
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/current/{tenant_id}")
async def get_current_subscription(tenant_id: str):
    """Get current active subscription for a tenant"""
    subscription = await subscriptions_collection.find_one(
        {"tenant_id": tenant_id},
        {"_id": 0},
        sort=[("created_at", -1)]
    )
    
    if not subscription:
        raise HTTPException(status_code=404, detail="No subscription found")
    
    # Calculate days remaining
    end_date = datetime.fromisoformat(subscription['end_date'])
    now = datetime.now(timezone.utc)
    days_remaining = (end_date - now).days
    
    subscription['days_remaining'] = max(0, days_remaining)
    
    return subscription

@router.get("/history/{tenant_id}")
async def get_subscription_history(tenant_id: str):
    """Get payment history for a tenant"""
    payments = await payments_collection.find(
        {"tenant_id": tenant_id, "payment_type": "subscription"},
        {"_id": 0},
        sort=[("created_at", -1)]
    ).to_list(100)
    
    return {"payments": payments, "count": len(payments)}

@router.post("/create")
async def create_subscription(tenant_id: str, plan_id: str, payment_id: str):
    """Create a new subscription after successful payment"""
    try:
        # Get plan details
        plan = await plans_collection.find_one({"plan_id": plan_id}, {"_id": 0})
        if not plan:
            raise HTTPException(status_code=404, detail="Plan not found")
        
        current_time = datetime.now(timezone.utc)
        end_date = current_time + timedelta(days=30 * plan['duration_months'])
        
        subscription_doc = {
            "subscription_id": f"sub_{tenant_id}_{int(current_time.timestamp())}",
            "tenant_id": tenant_id,
            "plan_id": plan_id,
            "plan_name": plan['name'],
            "amount": plan['price'],
            "status": SubscriptionStatus.ACTIVE,
            "start_date": current_time.isoformat(),
            "end_date": end_date.isoformat(),
            "last_payment_date": current_time.isoformat(),
            "payment_id": payment_id,
            "created_at": current_time.isoformat()
        }
        
        await subscriptions_collection.insert_one(subscription_doc)
        
        return {
            "success": True,
            "subscription": subscription_doc,
            "message": "Subscription created successfully"
        }
    except Exception as e:
        logger.error(f"Error creating subscription: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/plans")
async def get_plans():
    """Get all available subscription plans"""
    plans = await plans_collection.find({"is_active": True}, {"_id": 0}).to_list(100)
    return {"plans": plans}