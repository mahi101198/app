from fastapi import APIRouter, HTTPException, Depends
from models import UserCreate, UserLogin, TenantCreate, UserRole
from database import auth_users_collection, tenants_collection
from datetime import datetime, timezone
from pydantic import BaseModel
import uuid
import firebase_admin
from firebase_admin import auth as firebase_auth
import logging

router = APIRouter()
logger = logging.getLogger(__name__)


class RegisterRequest(BaseModel):
    user_data: UserCreate
    tenant_data: TenantCreate


class TokenRequest(BaseModel):
    token: str


@router.post("/register")
async def register_dairy_owner(payload: RegisterRequest):
    """Register a new dairy owner - called after payment success"""
    user_data = payload.user_data
    tenant_data = payload.tenant_data
    firebase_user = None
    try:
        # Check if Firebase user already exists (e.g., from frontend createUserWithEmailAndPassword)
        try:
            firebase_user = firebase_auth.get_user_by_email(user_data.email)
            uid = firebase_user.uid
        except firebase_admin.auth.UserNotFoundError:
            # Create Firebase user
            firebase_user = firebase_auth.create_user(
                email=user_data.email,
                password=user_data.password,
                display_name=user_data.name
            )
            uid = firebase_user.uid
        
        tenant_id = str(uuid.uuid4())
        current_time = datetime.now(timezone.utc).isoformat()
        
        # Check if already registered
        existing = await auth_users_collection.find_one({"uid": uid})
        if existing:
            return {
                "success": True,
                "uid": uid,
                "tenant_id": existing.get("tenant_id"),
                "message": "User already registered"
            }
        
        # Create tenant document
        tenant_doc = {
            "tenant_id": tenant_id,
            "dairy_name": tenant_data.dairy_name,
            "owner_name": tenant_data.owner_name,
            "email": tenant_data.email,
            "mobile": tenant_data.mobile,
            "address": tenant_data.address,
            "city": tenant_data.city,
            "state": tenant_data.state,
            "pin_code": tenant_data.pin_code,
            "status": "active",
            "created_at": current_time,
            "owner_uid": uid
        }
        await tenants_collection.insert_one(tenant_doc)
        
        # Create auth_user document
        auth_user_doc = {
            "uid": uid,
            "email": user_data.email,
            "role": UserRole.DAIRY_ADMIN,
            "tenant_id": tenant_id,
            "name": user_data.name,
            "mobile": user_data.mobile,
            "is_active": True,
            "created_at": current_time
        }
        await auth_users_collection.insert_one(auth_user_doc)
        
        return {
            "success": True,
            "uid": uid,
            "tenant_id": tenant_id,
            "message": "Dairy owner registered successfully"
        }
        
    except firebase_admin.auth.EmailAlreadyExistsError:
        raise HTTPException(status_code=400, detail="Email already exists")
    except Exception as e:
        logger.error(f"Registration error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")

@router.post("/verify-token")
async def verify_token(payload: TokenRequest):
    """Verify Firebase token and return user details"""
    try:
        decoded_token = firebase_auth.verify_id_token(payload.token)
        uid = decoded_token['uid']
        
        # Get user from database
        user = await auth_users_collection.find_one({"uid": uid}, {"_id": 0})
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "success": True,
            "user": user
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")

from auth_dependencies import get_current_user

@router.get("/user/{uid}")
async def get_user(uid: str, requester: dict = Depends(get_current_user)):
    """Get user details by UID (own profile or super admin)"""
    # Users can only see their own profile, unless super admin
    if requester.get('uid') != uid and requester.get('role') != 'super_admin':
        raise HTTPException(status_code=403, detail="Access denied")
    user = await auth_users_collection.find_one({"uid": uid}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user