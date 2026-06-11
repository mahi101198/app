from pydantic import BaseModel, HttpUrl
from typing import Optional
from datetime import datetime

class AppSettingsResponse(BaseModel):
    setup_fee: int
    trial_days: int
    payment_page_url: str
    support_whatsapp: Optional[str] = None
    support_phone: Optional[str] = None
    support_email: Optional[str] = None
    android_app_url: Optional[str] = None
    updated_at: Optional[datetime] = None
    updated_by: Optional[str] = None

class AppSettingsUpdate(BaseModel):
    setup_fee: Optional[int] = None
    trial_days: Optional[int] = None
    payment_page_url: Optional[str] = None
    support_whatsapp: Optional[str] = None
    support_phone: Optional[str] = None
    support_email: Optional[str] = None
    android_app_url: Optional[str] = None
