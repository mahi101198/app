from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from app.core.security import get_current_user
from app.db.database import get_db
from app.services.app_settings_service import AppSettingsService
from app.repositories.app_settings_repository import AppSettingsRepository
from app.schemas.app_settings import AppSettingsResponse, AppSettingsUpdate
from app.services.storage_service import StorageService

router = APIRouter()

# Shared storage service instance
_storage = StorageService()

def _get_service(db=Depends(get_db)) -> AppSettingsService:
    return AppSettingsService(AppSettingsRepository(db))

@router.get("", response_model=AppSettingsResponse)
async def get_app_settings(
    service: AppSettingsService = Depends(_get_service)
):
    """Get public app settings (setup fee, trial days, payment page url)."""
    return await service.get_settings()

@router.put("", response_model=AppSettingsResponse)
async def update_app_settings(
    data: AppSettingsUpdate,
    current_user: dict = Depends(get_current_user),
    service: AppSettingsService = Depends(_get_service)
):
    """Update app settings. Super Admin only."""
    if current_user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Super Admin only")
    return await service.update_settings(data, current_user["uid"])


@router.post("/upload-apk", response_model=AppSettingsResponse)
async def upload_apk(
    file: UploadFile = File(...),
    current_user: dict = Depends(get_current_user),
    service: AppSettingsService = Depends(_get_service),
):
    """
    Upload an APK file to Firebase Storage and save the public URL
    as android_app_url in app_settings. Super Admin only.
    """
    if current_user.get("role") != "super_admin":
        raise HTTPException(status_code=403, detail="Super Admin only")

    # Validate file type
    filename = file.filename or "dairybook.apk"
    if not filename.lower().endswith(".apk"):
        raise HTTPException(
            status_code=400,
            detail="Only .apk files are allowed."
        )

    # Size guard — max 200 MB
    MAX_SIZE_BYTES = 200 * 1024 * 1024
    contents = await file.read()
    if len(contents) > MAX_SIZE_BYTES:
        raise HTTPException(
            status_code=413,
            detail=f"APK exceeds maximum allowed size of 200 MB."
        )

    try:
        public_url = await _storage.upload_apk(contents, filename)
    except Exception as exc:
        raise HTTPException(
            status_code=500,
            detail=f"Failed to upload APK to Firebase Storage: {exc}"
        )

    # Save URL to app_settings
    from app.schemas.app_settings import AppSettingsUpdate as Upd
    updated = await service.update_settings(
        Upd(android_app_url=public_url),
        current_user["uid"]
    )
    return updated
