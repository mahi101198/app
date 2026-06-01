from pydantic import BaseModel, EmailStr, Field, ConfigDict
from typing import Optional, List
from datetime import datetime
from enum import Enum

class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    DAIRY_ADMIN = "dairy_admin"
    COLLECTOR = "collector"

class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    GRACE = "grace"
    EXPIRED = "expired"
    LOCKED = "locked"

class PaymentStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"

class TenantStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    INACTIVE = "inactive"

# User Models
class UserCreate(BaseModel):
    email: EmailStr
    password: str
    name: str
    mobile: str

class UserLogin(BaseModel):
    email: EmailStr
    password: str

class AuthUser(BaseModel):
    model_config = ConfigDict(extra="ignore")
    uid: str
    email: EmailStr
    role: UserRole
    tenant_id: Optional[str] = None
    name: str
    mobile: Optional[str] = None
    is_active: bool = True
    created_at: str

# Tenant Models
class TenantCreate(BaseModel):
    dairy_name: str
    owner_name: str
    email: EmailStr
    mobile: str
    address: str
    city: str
    state: str
    pin_code: str

class Tenant(BaseModel):
    model_config = ConfigDict(extra="ignore")
    tenant_id: str
    dairy_name: str
    owner_name: str
    email: EmailStr
    mobile: str
    address: str
    city: str
    state: str
    pin_code: str
    logo_url: Optional[str] = None
    tagline: Optional[str] = None
    status: TenantStatus = TenantStatus.ACTIVE
    created_at: str
    last_login: Optional[str] = None

# Collector Models
class CollectorCreate(BaseModel):
    name: str
    email: EmailStr
    mobile: str

class Collector(BaseModel):
    model_config = ConfigDict(extra="ignore")
    uid: str
    tenant_id: str
    name: str
    email: EmailStr
    mobile: str
    is_active: bool = True
    created_at: str

# Subscription Models
class PlanType(str, Enum):
    BASIC = "basic"
    SUPER = "super"
    ENTERPRISE = "enterprise"

class Plan(BaseModel):
    model_config = ConfigDict(extra="ignore")
    plan_id: str
    name: str
    price: int  # in rupees
    duration_months: int = 1
    max_collectors: Optional[int] = None
    max_customers: Optional[int] = None
    features: List[str] = []
    is_active: bool = True

class Subscription(BaseModel):
    model_config = ConfigDict(extra="ignore")
    subscription_id: str
    tenant_id: str
    plan_id: str
    plan_name: str
    amount: int
    status: SubscriptionStatus
    start_date: str
    end_date: str
    last_payment_date: Optional[str] = None
    created_at: str

# Payment Models
class PaymentCreate(BaseModel):
    tenant_id: str
    amount: int
    payment_type: str  # "setup" or "subscription"

class Payment(BaseModel):
    model_config = ConfigDict(extra="ignore")
    payment_id: str
    tenant_id: str
    order_id: str
    amount: int
    status: PaymentStatus
    payment_type: str
    razorpay_payment_id: Optional[str] = None
    razorpay_signature: Optional[str] = None
    created_at: str

# Support Models
class SupportTicketCreate(BaseModel):
    subject: str
    message: str

class SupportTicket(BaseModel):
    model_config = ConfigDict(extra="ignore")
    ticket_id: str
    tenant_id: str
    subject: str
    message: str
    status: str = "open"
    created_at: str

# Dashboard Stats
class SuperAdminStats(BaseModel):
    total_tenants: int
    active_subscriptions: int
    revenue_this_month: int
    new_signups_this_week: int