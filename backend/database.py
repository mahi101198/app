from motor.motor_asyncio import AsyncIOMotorClient
import os
from dotenv import load_dotenv

load_dotenv()

mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]

# Collections
tenants_collection = db.tenants
auth_users_collection = db.auth_users
subscriptions_collection = db.subscriptions
collectors_collection = db.collectors
plans_collection = db.plans
payments_collection = db.payments
support_tickets_collection = db.support_tickets
platform_settings_collection = db.platform_settings

async def get_database():
    return db