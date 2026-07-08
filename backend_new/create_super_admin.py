"""
create_super_admin.py
---------------------
One-off script: creates a super_admin user in Firebase Auth
and stores the profile in the `auth_users` Firestore collection.

Run from the backend_new directory (with venv active):
    python create_super_admin.py
"""
import datetime

import firebase_admin
from firebase_admin import auth, credentials, firestore as fs_admin

# ── Config ────────────────────────────────────────────────────────────────────
CRED_PATH = "/home/mahi/Desktop/DairyBook/project/app/backend_new/firebase-admin.json"
EMAIL     = "support@shritech.digital"
PASSWORD  = "mahendrA@123"
ROLE      = "super_admin"
# ─────────────────────────────────────────────────────────────────────────────


def init_firebase():
    if not firebase_admin._apps:
        cred = credentials.Certificate(CRED_PATH)
        firebase_admin.initialize_app(cred)


def create_super_admin():
    init_firebase()
    # Use firebase_admin's built-in client — picks up the initialised app automatically
    db = fs_admin.client()

    # 1. Check if user already exists in Firebase Auth
    try:
        existing = auth.get_user_by_email(EMAIL)
        uid = existing.uid
        print(f"[INFO] Firebase Auth user already exists: uid={uid}")
    except auth.UserNotFoundError:
        # Create the Firebase Auth user
        user_record = auth.create_user(
            email=EMAIL,
            password=PASSWORD,
            display_name="Varsha (Super Admin)",
            email_verified=True,
        )
        uid = user_record.uid
        print(f"[OK] Firebase Auth user created: uid={uid}")

    # 2. Set the custom claim so tokens carry the role
    auth.set_custom_user_claims(uid, {"role": ROLE})
    print(f"[OK] Custom claim set: role={ROLE}")

    # 3. Upsert the Firestore profile in `auth_users` (sync client)
    now = datetime.datetime.utcnow()
    user_doc = {
        "uid":          uid,
        "email":        EMAIL,
        "role":         ROLE,
        "is_active":    True,
        "tenant_id":    None,          # super_admin has no tenant
        "created_at":   now,
        "updated_at":   now,
        "display_name": "Varsha (Super Admin)",
    }
    db.collection("auth_users").document(uid).set(user_doc, merge=True)
    print(f"[OK] Firestore auth_users document upserted for uid={uid}")
    print("\n✅  Super admin created successfully!")
    print(f"   Email    : {EMAIL}")
    print(f"   UID      : {uid}")
    print(f"   Role     : {ROLE}")


if __name__ == "__main__":
    create_super_admin()
