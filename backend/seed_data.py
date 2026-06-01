import asyncio
from database import plans_collection, auth_users_collection, platform_settings_collection
from models import UserRole
import uuid
from datetime import datetime, timezone
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

async def seed_plans():
    """Seed default subscription plans"""
    plans = [
        {
            "plan_id": "plan_basic",
            "name": "Basic",
            "price": 100,
            "duration_months": 1,
            "max_collectors": 5,
            "max_customers": 100,
            "features": [
                "Digital collection tracking",
                "Basic reports",
                "Email support",
                "Mobile app access"
            ],
            "is_active": True
        },
        {
            "plan_id": "plan_super",
            "name": "Super",
            "price": 500,
            "duration_months": 1,
            "max_collectors": 15,
            "max_customers": 500,
            "features": [
                "Everything in Basic",
                "Advanced analytics",
                "PDF bill generation",
                "Priority support",
                "Custom branding"
            ],
            "is_active": True
        },
        {
            "plan_id": "plan_enterprise",
            "name": "Enterprise",
            "price": 1000,
            "duration_months": 1,
            "max_collectors": None,
            "max_customers": None,
            "features": [
                "Everything in Super",
                "Unlimited collectors",
                "Unlimited customers",
                "Dedicated support",
                "API access",
                "Custom integrations"
            ],
            "is_active": True
        }
    ]
    
    for plan in plans:
        existing = await plans_collection.find_one({"plan_id": plan['plan_id']})
        if not existing:
            await plans_collection.insert_one(plan)
            logger.info(f"Created plan: {plan['name']}")
        else:
            logger.info(f"Plan already exists: {plan['name']}")

async def seed_super_admin():
    """Create super admin user (only in Firebase manually, then add to DB)"""
    # Note: Super admin Firebase account must be created manually
    # This just creates the DB record if Firebase UID is provided
    
    super_admin_uid = "SUPER_ADMIN_UID"  # Replace with actual Firebase UID
    
    existing = await auth_users_collection.find_one({"uid": super_admin_uid})
    if not existing:
        admin_doc = {
            "uid": super_admin_uid,
            "email": "admin@shritech.com",
            "role": UserRole.SUPER_ADMIN,
            "tenant_id": None,
            "name": "Super Admin",
            "mobile": "+91 9999999999",
            "is_active": True,
            "created_at": datetime.now(timezone.utc).isoformat()
        }
        await auth_users_collection.insert_one(admin_doc)
        logger.info("Super admin record created")
    else:
        logger.info("Super admin already exists")

async def seed_platform_settings():
    """Seed default platform settings"""
    settings = [
        {
            "setting_key": "grace_period_days",
            "setting_value": "7"
        },
        {
            "setting_key": "support_email",
            "setting_value": "support@shritech.com"
        },
        {
            "setting_key": "support_phone",
            "setting_value": "+91 9876543210"
        },
        {
            "setting_key": "app_download_link",
            "setting_value": "https://play.google.com/store/apps/details?id=com.shritech.dairy"
        }
    ]
    
    for setting in settings:
        existing = await platform_settings_collection.find_one({"setting_key": setting['setting_key']})
        if not existing:
            await platform_settings_collection.insert_one(setting)
            logger.info(f"Created setting: {setting['setting_key']}")

async def main():
    logger.info("Starting database seeding...")
    await seed_plans()
    await seed_platform_settings()
    # await seed_super_admin()  # Uncomment after creating Firebase super admin
    logger.info("Database seeding completed!")

if __name__ == "__main__":
    asyncio.run(main())