"""
app/services/activity_service.py
----------------------------------
Business logic for activity logs.
"""
import logging
from app.repositories.activity_repository import ActivityRepository

logger = logging.getLogger(__name__)


class ActivityService:
    def __init__(self, activity_repo: ActivityRepository):
        self.activity_repo = activity_repo

    async def get_recent(self, tenant_id: str, limit: int = 10) -> dict:
        logs = await self.activity_repo.list_for_tenant(tenant_id, limit=limit)
        return {"logs": logs, "count": len(logs)}
