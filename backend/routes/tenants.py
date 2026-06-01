from fastapi import APIRouter, HTTPException, Depends, UploadFile, File
from models import Tenant, TenantStatus
from database import tenants_collection, auth_users_collection
from auth_dependencies import get_current_user, require_dairy_admin
from datetime import datetime, timezone
import logging

router = APIRouter()
logger = logging.getLogger(__name__)

@router.get("/profile/{tenant_id}")
async def get_tenant_profile(tenant_id: str, user: dict = Depends(get_current_user)):
    """Get tenant profile details"""
    # Multi-tenant isolation
    if user.get('role') != 'super_admin' and user.get('tenant_id') != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied to this tenant")
    
    tenant = await tenants_collection.find_one({"tenant_id": tenant_id}, {"_id": 0})
    if not tenant:
        raise HTTPException(status_code=404, detail="Tenant not found")
    return tenant

@router.put("/profile/{tenant_id}")
async def update_tenant_profile(tenant_id: str, updates: dict, user: dict = Depends(require_dairy_admin)):
    """Update tenant profile"""
    # Multi-tenant isolation
    if user.get('role') != 'super_admin' and user.get('tenant_id') != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied to this tenant")
    allowed_fields = ["dairy_name", "tagline", "address", "mobile", "email", "city", "state", "pin_code"]
    update_data = {k: v for k, v in updates.items() if k in allowed_fields}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    result = await tenants_collection.update_one(
        {"tenant_id": tenant_id},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Tenant not found or no changes made")
    
    return {"success": True, "message": "Profile updated successfully"}

@router.post("/profile/{tenant_id}/logo")
async def upload_logo(tenant_id: str, logo_url: str, user: dict = Depends(require_dairy_admin)):
    """Update tenant logo URL (after upload to Firebase Storage)"""
    result = await tenants_collection.update_one(
        {"tenant_id": tenant_id},
        {"$set": {"logo_url": logo_url}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Tenant not found")
    
    return {"success": True, "logo_url": logo_url}

@router.get("/stats/{tenant_id}")
async def get_tenant_stats(tenant_id: str, user: dict = Depends(get_current_user)):
    """Get basic stats for a tenant"""
    # Multi-tenant isolation
    if user.get('role') != 'super_admin' and user.get('tenant_id') != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied to this tenant")
    # Get collectors count
    collectors_count = await auth_users_collection.count_documents({
        "tenant_id": tenant_id,
        "role": "collector"
    })
    
    return {
        "collectors_count": collectors_count,
        "customers_count": 0,  # Will be synced from Android app
        "collections_count": 0  # Will be synced from Android app
    }