from fastapi import APIRouter, HTTPException, Depends
from models import CollectorCreate, Collector, UserRole
from database import auth_users_collection, tenants_collection
from auth_dependencies import require_dairy_admin, require_tenant_access
from datetime import datetime, timezone
import uuid
import firebase_admin
from firebase_admin import auth as firebase_auth
import logging
import os
import asyncio
import resend

router = APIRouter()
logger = logging.getLogger(__name__)

# Initialize Resend
resend.api_key = os.environ.get('RESEND_API_KEY', '')
SENDER_EMAIL = os.environ.get('SENDER_EMAIL', 'onboarding@resend.dev')

@router.post("/create")
async def create_collector(collector_data: CollectorCreate, tenant_id: str, user: dict = Depends(require_dairy_admin)):
    """Create a new collector for a dairy"""
    # Multi-tenant isolation
    if user.get('role') != 'super_admin' and user.get('tenant_id') != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied to this tenant")
    try:
        # Generate temporary password
        temp_password = f"Dairy@{uuid.uuid4().hex[:8]}"
        
        # Create Firebase user
        firebase_user = firebase_auth.create_user(
            email=collector_data.email,
            password=temp_password,
            display_name=collector_data.name
        )
        
        uid = firebase_user.uid
        current_time = datetime.now(timezone.utc).isoformat()
        
        # Create collector document in auth_users
        collector_doc = {
            "uid": uid,
            "email": collector_data.email,
            "role": UserRole.COLLECTOR,
            "tenant_id": tenant_id,
            "name": collector_data.name,
            "mobile": collector_data.mobile,
            "is_active": True,
            "created_at": current_time
        }
        await auth_users_collection.insert_one(collector_doc)
        
        # Get tenant details for email
        tenant = await tenants_collection.find_one({"tenant_id": tenant_id}, {"_id": 0}) or {}
        
        # Send email with credentials (async)
        try:
            email_html = f"""
            <div style="font-family: Arial, sans-serif; max-width: 600px; margin: 0 auto;">
                <h2>Welcome to {tenant.get('dairy_name', 'Shritech Digital')}!</h2>
                <p>Hi {collector_data.name},</p>
                <p>You have been added as a collector. Here are your login credentials:</p>
                <div style="background: #f5f5f5; padding: 15px; border-radius: 5px; margin: 20px 0;">
                    <p><strong>Email:</strong> {collector_data.email}</p>
                    <p><strong>Temporary Password:</strong> {temp_password}</p>
                </div>
                <p>Please download the Shritech Digital app and login with these credentials.</p>
                <p><strong>Important:</strong> Please change your password after first login.</p>
                <p>Best regards,<br>{tenant.get('dairy_name', 'Shritech Digital Team')}</p>
            </div>
            """
            
            await asyncio.to_thread(
                resend.Emails.send,
                {
                    "from": SENDER_EMAIL,
                    "to": [collector_data.email],
                    "subject": f"Welcome to {tenant.get('dairy_name', 'Shritech Digital')} - Login Credentials",
                    "html": email_html
                }
            )
            logger.info(f"Invitation email sent to {collector_data.email}")
        except Exception as email_error:
            logger.error(f"Failed to send email: {str(email_error)}")
            # Don't fail the request if email fails
        
        return {
            "success": True,
            "collector": {
                "uid": uid,
                "name": collector_data.name,
                "email": collector_data.email,
                "mobile": collector_data.mobile,
                "temp_password": temp_password
            },
            "message": "Collector created successfully. Credentials sent via email."
        }
        
    except firebase_admin.auth.EmailAlreadyExistsError:
        raise HTTPException(status_code=400, detail="Email already exists")
    except Exception as e:
        logger.error(f"Error creating collector: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create collector: {str(e)}")

@router.get("/list/{tenant_id}")
async def list_collectors(tenant_id: str, user: dict = Depends(require_dairy_admin)):
    """Get all collectors for a tenant"""
    # Multi-tenant isolation: dairy_admin can only access their own tenant
    if user.get('role') != 'super_admin' and user.get('tenant_id') != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied to this tenant")
    
    collectors = await auth_users_collection.find(
        {"tenant_id": tenant_id, "role": UserRole.COLLECTOR},
        {"_id": 0}
    ).to_list(1000)
    
    return {"collectors": collectors, "count": len(collectors)}

@router.put("/update/{uid}")
async def update_collector(uid: str, updates: dict, user: dict = Depends(require_dairy_admin)):
    """Update collector details"""
    allowed_fields = ["name", "mobile", "is_active"]
    update_data = {k: v for k, v in updates.items() if k in allowed_fields}
    
    if not update_data:
        raise HTTPException(status_code=400, detail="No valid fields to update")
    
    result = await auth_users_collection.update_one(
        {"uid": uid, "role": UserRole.COLLECTOR},
        {"$set": update_data}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Collector not found")
    
    return {"success": True, "message": "Collector updated successfully"}

@router.delete("/delete/{uid}")
async def delete_collector(uid: str, user: dict = Depends(require_dairy_admin)):
    """Deactivate a collector"""
    result = await auth_users_collection.update_one(
        {"uid": uid, "role": UserRole.COLLECTOR},
        {"$set": {"is_active": False}}
    )
    
    if result.modified_count == 0:
        raise HTTPException(status_code=404, detail="Collector not found")
    
    return {"success": True, "message": "Collector deactivated successfully"}