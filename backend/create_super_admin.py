"""
Create a super admin user.
Run: python create_super_admin.py <email> <password> <name>
"""
import sys
import asyncio
import firebase_admin
from firebase_admin import credentials, auth as firebase_auth
from motor.motor_asyncio import AsyncIOMotorClient
from datetime import datetime, timezone
import os
from dotenv import load_dotenv
from pathlib import Path

load_dotenv(Path(__file__).parent / '.env')

# Initialize Firebase Admin SDK
firebase_cred_path = os.environ.get('FIREBASE_ADMIN_CREDENTIALS')
if firebase_cred_path and Path(firebase_cred_path).exists():
    cred = credentials.Certificate(firebase_cred_path)
    if not firebase_admin._apps:
        firebase_admin.initialize_app(cred)

# MongoDB
mongo_url = os.environ['MONGO_URL']
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ['DB_NAME']]


async def create_super_admin(email: str, password: str, name: str):
    """Create super admin in Firebase and MongoDB"""
    try:
        # Check if exists in Firebase
        try:
            user = firebase_auth.get_user_by_email(email)
            uid = user.uid
            print(f"Firebase user already exists: {uid}")
        except firebase_admin.auth.UserNotFoundError:
            user = firebase_auth.create_user(
                email=email,
                password=password,
                display_name=name
            )
            uid = user.uid
            print(f"Created Firebase user: {uid}")

        # Check if exists in DB
        existing = await db.auth_users.find_one({"uid": uid})
        if existing:
            # Update to super_admin
            await db.auth_users.update_one(
                {"uid": uid},
                {"$set": {"role": "super_admin", "is_active": True, "name": name}}
            )
            print(f"Updated existing user to super_admin: {email}")
        else:
            await db.auth_users.insert_one({
                "uid": uid,
                "email": email,
                "role": "super_admin",
                "tenant_id": None,
                "name": name,
                "mobile": None,
                "is_active": True,
                "created_at": datetime.now(timezone.utc).isoformat()
            })
            print(f"Created super admin in DB: {email}")

        print(f"\n✓ Super admin ready!")
        print(f"  Email: {email}")
        print(f"  Password: {password}")
        print(f"  UID: {uid}")
        print(f"\nLogin at: /login")

    except Exception as e:
        print(f"Error: {e}")
        raise


if __name__ == "__main__":
    if len(sys.argv) < 4:
        # Use default values
        email = "admin@shritech.com"
        password = "ShritechAdmin@2026"
        name = "Super Admin"
        print(f"Using defaults: {email} / {password}")
    else:
        email = sys.argv[1]
        password = sys.argv[2]
        name = sys.argv[3]
    
    asyncio.run(create_super_admin(email, password, name))
