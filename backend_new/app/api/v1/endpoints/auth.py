"""
app/api/v1/endpoints/auth.py
------------------------------
Auth endpoints — thin handlers that delegate to AuthService.
"""
from fastapi import APIRouter, Depends

from app.core.security import get_current_user
from app.db.database import get_db
from app.repositories.user_repository import UserRepository
from app.repositories.tenant_repository import TenantRepository
from app.schemas.auth import RegisterRequest, TokenVerifyRequest
from app.services.auth_service import AuthService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> AuthService:
    return AuthService(UserRepository(db), TenantRepository(db))


@router.post("/register", summary="Register a new dairy owner")
async def register_dairy_owner(
    payload: RegisterRequest,
    service: AuthService = Depends(_get_service),
):
    return await service.register_dairy_owner(payload)


@router.post("/verify-token", summary="Verify Firebase ID token")
async def verify_token(
    payload: TokenVerifyRequest,
    service: AuthService = Depends(_get_service),
):
    user = await service.verify_token_and_get_user(payload.token)
    return {"success": True, "user": user}


@router.get("/me", summary="Get current user profile")
async def get_me(
    user: dict = Depends(get_current_user),
    db=Depends(get_db)
):
    if user.get("tenant_id"):
        tenant = await TenantRepository(db).get_by_id(user["tenant_id"])
        if tenant:
            user["tenant_status"] = tenant.get("status")
            user["active_subscription_id"] = tenant.get("active_subscription_id")
            user["subscription_status"] = tenant.get("subscription_status")
    return user


@router.get("/user/{uid}", summary="Get user by UID")
async def get_user(
    uid: str,
    requester: dict = Depends(get_current_user),
    db=Depends(get_db),
):
    from fastapi import HTTPException, status

    if requester.get("uid") != uid and requester.get("role") != "super_admin":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="Access denied"
        )
    user = await UserRepository(db).get_by_uid(uid)
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="User not found"
        )
    return user
