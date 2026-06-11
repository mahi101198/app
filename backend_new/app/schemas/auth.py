from pydantic import BaseModel, EmailStr
from typing import Optional


class RegisterRequest(BaseModel):
    """
    Flat registration payload sent from the signup form.
    Address/location details are collected later during onboarding.
    """
    email: EmailStr
    password: str
    name: str
    dairy_name: str
    mobile: Optional[str] = ""


class TokenVerifyRequest(BaseModel):
    token: str


class RegisterResponse(BaseModel):
    success: bool
    uid: str
    tenant_id: str
    message: str


class TokenVerifyResponse(BaseModel):
    success: bool
    user: dict
