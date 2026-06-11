"""
app/api/v1/endpoints/activity.py
----------------------------------
Activity log endpoints.
"""
from fastapi import APIRouter, Depends, Query

from app.core.security import get_current_user, tenant_guard
from app.db.database import get_db
from app.repositories.activity_repository import ActivityRepository
from app.services.activity_service import ActivityService

router = APIRouter()


def _get_service(db=Depends(get_db)) -> ActivityService:
    return ActivityService(ActivityRepository(db))


@router.get("/{tenant_id}", summary="Get recent activity logs for a tenant")
async def get_activity_logs(
    tenant_id: str,
    limit: int = Query(default=10, ge=1, le=50),
    user: dict = Depends(get_current_user),
    service: ActivityService = Depends(_get_service),
):
    tenant_guard(tenant_id, user)
    return await service.get_recent(tenant_id, limit=limit)
