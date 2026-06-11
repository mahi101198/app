from pydantic import BaseModel, EmailStr
from typing import Optional
from app.models.enums import TenantStatus


class TenantCreateSchema(BaseModel):
    dairy_name: str
    owner_name: str
    email: EmailStr
    mobile: str
    address: str
    city: str
    state: str
    pin_code: str


class TenantUpdateSchema(BaseModel):
    dairy_name: Optional[str] = None
    tagline: Optional[str] = None
    address: Optional[str] = None
    mobile: Optional[str] = None
    email: Optional[EmailStr] = None
    city: Optional[str] = None
    state: Optional[str] = None
    pin_code: Optional[str] = None


class TenantResponse(BaseModel):
    tenant_id: str
    dairy_name: str
    owner_name: str
    email: str
    mobile: str
    address: str
    city: str
    state: str
    pin_code: str
    logo_url: Optional[str] = None
    tagline: Optional[str] = None
    status: TenantStatus
    created_at: str
    last_login: Optional[str] = None


class TenantStatsResponse(BaseModel):
    collectors_count: int
    customers_count: int
    collections_count: int
