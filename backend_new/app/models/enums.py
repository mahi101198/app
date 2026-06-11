"""
app/models/enums.py
-------------------
Domain-level enumerations shared across the application.
"""
from enum import Enum


class UserRole(str, Enum):
    SUPER_ADMIN = "super_admin"
    DAIRY_ADMIN = "dairy_admin"
    COLLECTOR = "collector"
    CUSTOMER = "customer"


class TenantStatus(str, Enum):
    ACTIVE = "active"
    SUSPENDED = "suspended"
    INACTIVE = "inactive"
    UPDATE_SOFTWARE = "update_software"


class SubscriptionStatus(str, Enum):
    ACTIVE = "active"
    GRACE = "grace"
    EXPIRED = "expired"
    LOCKED = "locked"
    SUSPENDED = "suspended"
    UPDATE_SOFTWARE = "update_software"


class PaymentStatus(str, Enum):
    PENDING = "pending"
    SUCCESS = "success"
    FAILED = "failed"


class PaymentType(str, Enum):
    SETUP = "setup"
    RENEWAL = "renewal"
    SUBSCRIPTION = "subscription"
