"""
app/repositories/app_settings_repository.py
-------------------------------------------
Firestore operations for the `app_settings` collection.
"""
from google.cloud import firestore
from fastapi import HTTPException
from typing import Optional


class AppSettingsRepository:
    def __init__(self, db: firestore.AsyncClient):
        self.doc_ref = db.collection("app_settings").document("global")

    async def get(self) -> dict:
        doc = await self.doc_ref.get()
        if not doc.exists:
            raise HTTPException(
                status_code=503,
                detail="App settings are not configured in the database."
            )
        data = doc.to_dict()
        if "setup_fee" not in data or "trial_days" not in data or "payment_page_url" not in data:
            raise HTTPException(
                status_code=503,
                detail="App settings are missing required fields (setup_fee, trial_days, payment_page_url)."
            )
        return data

    async def update(self, data: dict) -> None:
        await self.doc_ref.set(data, merge=True)
