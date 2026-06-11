from pydantic import BaseModel
from typing import Optional, List
from app.models.enums import SubscriptionStatus


class SubscriptionCreateSchema(BaseModel):
    tenant_id: str
    plan_id: str
    payment_id: str


class PlanResponse(BaseModel):
    plan_id: str
    name: str
    price: int
    duration_months: int = 1
    max_collectors: Optional[int] = None
    max_customers: Optional[int] = None
    features: List[str] = []
    is_active: bool = True


class SubscriptionResponse(BaseModel):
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
    days_remaining: Optional[int] = None
