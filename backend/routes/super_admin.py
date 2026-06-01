from fastapi import APIRouter, HTTPException, Depends
from models import SuperAdminStats, TenantStatus, SubscriptionStatus, Plan
from database import (
    tenants_collection, subscriptions_collection, payments_collection,
    auth_users_collection, plans_collection, platform_settings_collection
)
from auth_dependencies import require_super_admin
from datetime import datetime, timezone, timedelta
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/stats")
async def get_super_admin_stats(_user: dict = Depends(require_super_admin)):
    """Get dashboard stats for super admin"""
    try:
        # Total tenants
        total_tenants = await tenants_collection.count_documents({})
        
        # Active subscriptions
        active_subscriptions = await subscriptions_collection.count_documents({
            "status": SubscriptionStatus.ACTIVE
        })
        
        # Revenue this month
        first_day_of_month = datetime.now(timezone.utc).replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        revenue_pipeline = [
            {
                "$match": {
                    "status": "success",
                    "created_at": {"$gte": first_day_of_month.isoformat()}
                }
            },
            {
                "$group": {
                    "_id": None,
                    "total": {"$sum": "$amount"}
                }
            }
        ]
        revenue_result = await payments_collection.aggregate(revenue_pipeline).to_list(1)
        revenue_this_month = revenue_result[0]['total'] if revenue_result else 0
        
        # New signups this week
        week_ago = datetime.now(timezone.utc) - timedelta(days=7)
        new_signups = await tenants_collection.count_documents({
            "created_at": {"$gte": week_ago.isoformat()}
        })
        
        return {
            "total_tenants": total_tenants,
            "active_subscriptions": active_subscriptions,
            "revenue_this_month": revenue_this_month,
            "new_signups_this_week": new_signups
        }
    except Exception as e:
        logger.error(f"Error fetching stats: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/tenants")
async def get_all_tenants(status: str = None, search: str = None, _user: dict = Depends(require_super_admin)):
    """Get all tenants with optional filters"""
    query = {}
    if status:
        query['status'] = status
    if search:
        query['$or'] = [
            {"dairy_name": {"$regex": search, "$options": "i"}},
            {"owner_name": {"$regex": search, "$options": "i"}},
            {"email": {"$regex": search, "$options": "i"}}
        ]
    
    tenants = await tenants_collection.find(query, {"_id": 0}).to_list(1000)
    return {"tenants": tenants, "count": len(tenants)}

@router.get("/tenants/{tenant_id}")
async def get_tenant_details(tenant_id: str, _user: dict = Depends(require_super_admin)):
    """Get detailed information about a specific tenant"""
    tenant = await tenants_collection.find_one({"tenant_id": tenant_id}, {"_id": 0})
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    # Get subscription info
    subscription = await subscriptions_collection.find_one(
        {"tenant_id": tenant_id},
        {"_id": 0},
        sort=[("created_at", -1)]
    )
    
    # Get collectors count
    collectors_count = await auth_users_collection.count_documents({
        "tenant_id": tenant_id,
        "role": "collector"
    })
    
    # Get payment history
    payments = await payments_collection.find(
        {"tenant_id": tenant_id, "status": "success"},
        {"_id": 0}
    ).to_list(10)
    
    return {
        "tenant": tenant,
        "subscription": subscription,
        "collectors_count": collectors_count,
        "payment_history": payments
    }

@router.put("/tenants/{tenant_id}/status")
async def update_tenant_status(tenant_id: str, status: TenantStatus, _user: dict = Depends(require_super_admin)):
    """Activate or suspend a tenant"""
    result = await tenants_collection.update_one(
        {"tenant_id": tenant_id},
        {"$set": {"status": status}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    return {"success": True, "message": f"Tenant status updated to {status}"}

@router.get("/subscriptions")
async def get_all_subscriptions(status: str = None, _user: dict = Depends(require_super_admin)):
    """Get all subscriptions with optional status filter"""
    query = {}
    if status:
        query['status'] = status
    
    subscriptions = await subscriptions_collection.find(query, {"_id": 0}).to_list(1000)
    return {"subscriptions": subscriptions, "count": len(subscriptions)}

@router.get("/revenue")
async def get_revenue_data(_user: dict = Depends(require_super_admin)):
    """Get revenue analytics"""
    # Total revenue
    total_revenue_pipeline = [
        {"$match": {"status": "success"}},
        {"$group": {"_id": None, "total": {"$sum": "$amount"}}}
    ]
    total_result = await payments_collection.aggregate(total_revenue_pipeline).to_list(1)
    total_revenue = total_result[0]['total'] if total_result else 0
    
    # Monthly breakdown (last 6 months)
    six_months_ago = datetime.now(timezone.utc) - timedelta(days=180)
    monthly_pipeline = [
        {
            "$match": {
                "status": "success",
                "created_at": {"$gte": six_months_ago.isoformat()}
            }
        },
        {
            "$group": {
                "_id": {"$substr": ["$created_at", 0, 7]},
                "revenue": {"$sum": "$amount"},
                "count": {"$sum": 1}
            }
        },
        {"$sort": {"_id": 1}}
    ]
    monthly_data = await payments_collection.aggregate(monthly_pipeline).to_list(12)
    
    return {
        "total_revenue": total_revenue,
        "monthly_breakdown": monthly_data
    }

@router.get("/plans")
async def get_all_plans(_user: dict = Depends(require_super_admin)):
    """Get all subscription plans"""
    plans = await plans_collection.find({}, {"_id": 0}).to_list(100)
    return {"plans": plans}

@router.post("/plans")
async def create_plan(plan_data: Plan, _user: dict = Depends(require_super_admin)):
    """Create a new subscription plan"""
    plan_doc = plan_data.model_dump()
    await plans_collection.insert_one(plan_doc)
    return {"success": True, "plan": plan_doc}

@router.put("/plans/{plan_id}")
async def update_plan(plan_id: str, updates: dict, _user: dict = Depends(require_super_admin)):
    """Update a subscription plan"""
    result = await plans_collection.update_one(
        {"plan_id": plan_id},
        {"$set": updates}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Plan not found")
    
    return {"success": True, "message": "Plan updated successfully"}