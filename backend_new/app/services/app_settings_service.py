"""
app/services/app_settings_service.py
------------------------------------
Service layer for application settings.
"""
from fastapi import HTTPException
from app.repositories.app_settings_repository import AppSettingsRepository
from app.schemas.app_settings import AppSettingsUpdate
from datetime import datetime, timezone

class AppSettingsService:
    def __init__(self, repo: AppSettingsRepository):
        self.repo = repo

    async def get_settings(self) -> dict:
        return await self.repo.get()

    async def update_settings(self, data: AppSettingsUpdate, admin_uid: str) -> dict:
        updates = data.model_dump(exclude_unset=True)
        if not updates:
            raise HTTPException(status_code=400, detail="No fields to update")
            
        if "setup_fee" in updates and updates["setup_fee"] < 1:
            raise HTTPException(status_code=400, detail="Setup fee must be at least 1")
        if "trial_days" in updates and updates["trial_days"] < 1:
            raise HTTPException(status_code=400, detail="Trial days must be at least 1")

        updates["updated_by"] = admin_uid
        updates["updated_at"] = datetime.now(timezone.utc)

        await self.repo.update(updates)
        return await self.repo.get()

    async def get_setup_fee(self) -> int:
        settings = await self.repo.get()
        return settings["setup_fee"]

    async def get_trial_days(self) -> int:
        settings = await self.repo.get()
        return settings["trial_days"]
