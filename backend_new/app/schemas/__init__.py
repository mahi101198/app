"""
app/schemas/
------------
Pydantic schemas for API request bodies and response shapes.
Separated from domain models/enums so the API contract is explicit.
"""

# ── Auth ──────────────────────────────────────────────────────────────────────
from .auth import (
    RegisterRequest,
    TokenVerifyRequest,
    RegisterResponse,
    TokenVerifyResponse,
)

# ── Tenant ────────────────────────────────────────────────────────────────────
from .tenant import (
    TenantCreateSchema,
    TenantUpdateSchema,
    TenantResponse,
    TenantStatsResponse,
)

# ── Collector ─────────────────────────────────────────────────────────────────
from .collector import (
    CollectorCreateSchema,
    CollectorUpdateSchema,
    CollectorResponse,
    CollectorListResponse,
)

# ── Subscription ──────────────────────────────────────────────────────────────
from .subscription import (
    SubscriptionCreateSchema,
    SubscriptionResponse,
    PlanResponse,
)

# ── Payment ───────────────────────────────────────────────────────────────────
from .payment import (
    CreateOrderSchema,
    VerifyPaymentSchema,
    CreateOrderResponse,
    VerifyPaymentResponse,
)

# ── Support ───────────────────────────────────────────────────────────────────
from .support import (
    SupportTicketCreateSchema,
    SupportTicketResponse,
)

# ── Super Admin ───────────────────────────────────────────────────────────────
from .super_admin import (
    SuperAdminStatsResponse,
    TenantStatusUpdateSchema,
    PlanCreateSchema,
    PlanUpdateSchema,
    RevenueResponse,
)

__all__ = [
    "RegisterRequest", "TokenVerifyRequest", "RegisterResponse", "TokenVerifyResponse",
    "TenantCreateSchema", "TenantUpdateSchema", "TenantResponse", "TenantStatsResponse",
    "CollectorCreateSchema", "CollectorUpdateSchema", "CollectorResponse", "CollectorListResponse",
    "SubscriptionCreateSchema", "SubscriptionResponse", "PlanResponse",
    "CreateOrderSchema", "VerifyPaymentSchema", "CreateOrderResponse", "VerifyPaymentResponse",
    "SupportTicketCreateSchema", "SupportTicketResponse",
    "SuperAdminStatsResponse", "TenantStatusUpdateSchema",
    "PlanCreateSchema", "PlanUpdateSchema", "RevenueResponse",
]
