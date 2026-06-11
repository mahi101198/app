from pydantic import BaseModel
from typing import List, Optional
from app.models.enums import TenantStatus


class SuperAdminStatsResponse(BaseModel):
    total_tenants: int
    active_subscriptions: int
    revenue_this_month: int
    new_signups_this_week: int


class TenantStatusUpdateSchema(BaseModel):
    status: TenantStatus


class PlanCreateSchema(BaseModel):
    plan_id: str
    name: str
    price: int
    duration_months: int = 1
    max_collectors: Optional[int] = None
    max_customers: Optional[int] = None
    features: List[str] = []
    is_active: bool = True


class PlanUpdateSchema(BaseModel):
    name: Optional[str] = None
    price: Optional[int] = None
    duration_months: Optional[int] = None
    max_collectors: Optional[int] = None
    max_customers: Optional[int] = None
    features: Optional[List[str]] = None
    is_active: Optional[bool] = None


class MonthlyRevenue(BaseModel):
    month: str  # "YYYY-MM"
    revenue: int
    count: int


class RevenueResponse(BaseModel):
    total_revenue: int
    monthly_breakdown: List[dict]


class SubscriptionExtendSchema(BaseModel):
    days: int


class SubscriptionPlanUpdateSchema(BaseModel):
    plan: str
