"""
app/api/v1/router.py
---------------------
Aggregates all v1 endpoint routers into a single APIRouter.
"""
from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    collectors,
    collections,
    activity,
    notifications,
    payments,
    plans,
    subscriptions,
    super_admin,
    support,
    tenants,
    app_settings,
    pay,
)

api_router = APIRouter()

api_router.include_router(auth.router,          prefix="/auth",         tags=["Auth"])
api_router.include_router(tenants.router,       prefix="/tenants",      tags=["Tenants"])
api_router.include_router(collectors.router,    prefix="/collectors",   tags=["Collectors"])
api_router.include_router(collections.router,   prefix="/collections",  tags=["Collections"])
api_router.include_router(activity.router,      prefix="/activity",     tags=["Activity"])
api_router.include_router(subscriptions.router, prefix="/subscriptions",tags=["Subscriptions"])
api_router.include_router(payments.router,      prefix="/payments",     tags=["Payments"])
api_router.include_router(plans.router,         prefix="/plans",        tags=["Plans"])
api_router.include_router(support.router,       prefix="/support",      tags=["Support"])
api_router.include_router(notifications.router, prefix="/notifications",tags=["Notifications"])
api_router.include_router(super_admin.router,   prefix="/super-admin",  tags=["Super Admin"])
api_router.include_router(app_settings.router,  prefix="/app-settings", tags=["App Settings"])
api_router.include_router(pay.router,           prefix="/pay",          tags=["Public Pay"])

