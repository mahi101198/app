"""
app/tasks/scheduler.py
------------------------
Background tasks scheduler, handling daily cron jobs.
"""
import logging
from datetime import datetime, timezone
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.db.database import get_db
from app.repositories.tenant_repository import TenantRepository
from app.repositories.subscription_repository import SubscriptionRepository

logger = logging.getLogger(__name__)

scheduler = AsyncIOScheduler()

async def daily_subscription_check():
    """
    Runs daily to find subscriptions that have expired and update their
    status in both the tenants and subscriptions collections.
    """
    logger.info("Starting daily_subscription_check background job...")
    try:
        db = await get_db()
        tenant_repo = TenantRepository(db)
        sub_repo = SubscriptionRepository(db)

        # We need to iterate over all tenants. 
        # For a massive SaaS, we would use pagination/streams. For now, stream them all.
        tenants = await tenant_repo.list_all()
        now = datetime.now(timezone.utc)

        updated_count = 0

        for tenant in tenants:
            tenant_id = tenant.get("tenant_id")
            end_date_str = tenant.get("subscription_end_date")
            current_status = tenant.get("subscription_status")
            active_sub_id = tenant.get("active_subscription_id")
            is_trial = tenant.get("is_trial", False)

            if not end_date_str or not current_status:
                continue

            # Parse end_date
            try:
                end_date_str_clean = end_date_str.replace("Z", "+00:00")
                end_date = datetime.fromisoformat(end_date_str_clean)
                if end_date.tzinfo is None:
                    end_date = end_date.replace(tzinfo=timezone.utc)
            except Exception as e:
                logger.error(f"Error parsing date for tenant {tenant_id}: {e}")
                continue

            delta_days = (end_date - now).days          # positive = days left; negative = days expired
            days_remaining = max(0, delta_days)
            days_since_expiry = max(0, -delta_days)

            # Re-evaluate status mathematically
            if delta_days > 0:
                if is_trial:
                    new_status = "trial" if days_remaining > 3 else "trial_expiring"
                else:
                    new_status = "active" if days_remaining > 7 else "expiring_soon"
            else:
                new_status = "grace" if days_since_expiry <= 2 else "locked"

            # If status has changed from what is in DB, we must update
            if new_status != current_status:
                logger.info(f"Tenant {tenant_id}: Status changed from {current_status} to {new_status}")

                # Derive tenant account status from subscription lifecycle:
                # — active / expiring_soon / trial / trial_expiring → account is active
                # — grace / locked / expired → account should be inactive
                ACTIVE_SUB_STATES = {"active", "expiring_soon", "trial", "trial_expiring"}
                tenant_account_status = "active" if new_status in ACTIVE_SUB_STATES else "inactive"

                # 1. Update Tenant doc (subscription_status + account status)
                await tenant_repo.update(
                    tenant_id,
                    {
                        "subscription_status": new_status,
                        "status": tenant_account_status,
                    },
                )

                # 2. Update Subscription doc if we know the active one
                if active_sub_id:
                    # Firestore patch
                    sub_ref = db.collection("subscriptions").document(active_sub_id)
                    await sub_ref.update({"status": new_status})

                logger.info(
                    f"Tenant {tenant_id}: tenant.status → {tenant_account_status}, "
                    f"subscription_status → {new_status}"
                )
                updated_count += 1

        logger.info(f"daily_subscription_check finished. Updated {updated_count} tenants.")

    except Exception as e:
        logger.error(f"daily_subscription_check failed: {e}", exc_info=True)


def start_scheduler():
    """Start the APScheduler and register jobs."""
    # Run every day at 00:01
    scheduler.add_job(
        daily_subscription_check,
        "cron",
        hour=0,
        minute=1,
        id="daily_subscription_check",
        replace_existing=True,
    )
    scheduler.start()
    logger.info("APScheduler started.")

def stop_scheduler():
    """Stop the APScheduler."""
    scheduler.shutdown()
    logger.info("APScheduler stopped.")
