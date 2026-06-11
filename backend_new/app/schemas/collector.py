from pydantic import BaseModel, EmailStr
from typing import Optional, List


class CollectorCreateSchema(BaseModel):
    name: str
    email: EmailStr
    mobile: str


class CollectorUpdateSchema(BaseModel):
    name: Optional[str] = None
    mobile: Optional[str] = None
    is_active: Optional[bool] = None


class CollectorToggleSchema(BaseModel):
    is_active: bool


class CollectorResponse(BaseModel):
    uid: str
    tenant_id: str
    name: str
    email: str
    mobile: str
    is_active: bool
    created_at: str
    temp_password: Optional[str] = None  # Only present at creation time


class CollectorListResponse(BaseModel):
    collectors: List[dict]
    count: int
