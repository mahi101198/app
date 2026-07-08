"""
app/api/v1/endpoints/collections.py
--------------------------------------
Milk collection endpoints:
  - Upsert daily collection (morning/evening)
  - Get collector's history
  - Get tenant chart data (7-day trend)
  - Get tenant collection report (date range)
"""
from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user, tenant_guard
from app.db.database import get_db
from app.repositories.collection_repository import CollectionRepository
from app.repositories.activity_repository import ActivityRepository
from app.repositories.audit_repository import AuditRepository
from app.schemas.collection import CollectionUpsertSchema, CollectionReportSchema
from app.services.collection_service import CollectionService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> CollectionService:
    return CollectionService(
        CollectionRepository(db),
        ActivityRepository(db),
        AuditRepository(db),
    )


@router.post("/upsert", summary="Upsert a daily milk collection entry")
async def upsert_collection(
    tenant_id: str,
    data: CollectionUpsertSchema,
    user: dict = Depends(get_current_user),
    service: CollectionService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.upsert(
        tenant_id=tenant_id,
        collector_uid=data.collector_uid,
        date=data.collection_date,
        session=data.session,
        litres=data.litres,
        customers_served=data.customers_served,
        changed_by=user.get("uid", data.collector_uid),
    )


@router.get("/history/{collector_uid}", summary="Get collector's collection history")
async def get_history(
    collector_uid: str,
    days: int = Query(default=7, ge=1, le=90),
    user: dict = Depends(get_current_user),
    service: CollectionService = Depends(_get_service),
):
    tenant_id = user.get("tenant_id")
    if not tenant_id:
        from fastapi import HTTPException, status
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Tenant ID missing")
    return await service.get_history(tenant_id, collector_uid, days=days)


@router.get("/chart/{tenant_id}", summary="Get 7-day collection chart data for a tenant")
async def get_chart(
    tenant_id: str,
    days: int = Query(default=7, ge=1, le=30),
    user: dict = Depends(get_current_user),
    service: CollectionService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.get_chart_data(tenant_id, days=days)


@router.get("/report/{tenant_id}", summary="Get collection report for a date range")
async def get_report(
    tenant_id: str,
    from_date: str = Query(..., description="YYYY-MM-DD"),
    to_date: str = Query(..., description="YYYY-MM-DD"),
    user: dict = Depends(get_current_user),
    service: CollectionService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.get_report(tenant_id, from_date, to_date)
