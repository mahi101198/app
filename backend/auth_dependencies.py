from fastapi import Depends, HTTPException, Header
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from firebase_admin import auth as firebase_auth
from database import auth_users_collection
from typing import Optional

security = HTTPBearer(auto_error=False)


async def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security)
) -> dict:
    """Verify Firebase token and return user details from DB"""
    if not credentials:
        raise HTTPException(status_code=401, detail="Missing authentication token")
    
    try:
        decoded_token = firebase_auth.verify_id_token(credentials.credentials)
        uid = decoded_token['uid']
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {str(e)}")
    
    user = await auth_users_collection.find_one({"uid": uid}, {"_id": 0})
    if not user:
        raise HTTPException(status_code=404, detail="User not found in database")
    
    if not user.get('is_active', True):
        raise HTTPException(status_code=403, detail="User account is inactive")
    
    return user


async def require_super_admin(user: dict = Depends(get_current_user)) -> dict:
    """Require super admin role"""
    if user.get('role') != 'super_admin':
        raise HTTPException(status_code=403, detail="Super admin access required")
    return user


async def require_dairy_admin(user: dict = Depends(get_current_user)) -> dict:
    """Require dairy admin role"""
    if user.get('role') not in ('dairy_admin', 'super_admin'):
        raise HTTPException(status_code=403, detail="Dairy admin access required")
    return user


async def require_tenant_access(tenant_id: str, user: dict = Depends(get_current_user)) -> dict:
    """Verify user has access to the specified tenant (own tenant or super admin)"""
    if user.get('role') == 'super_admin':
        return user
    if user.get('tenant_id') != tenant_id:
        raise HTTPException(status_code=403, detail="Access denied to this tenant")
    return user
