import os
import uuid
import pytest
import requests
from dotenv import load_dotenv
from pathlib import Path

# Load frontend .env to get REACT_APP_BACKEND_URL
load_dotenv(Path(__file__).resolve().parents[2] / "frontend" / ".env")
# Also load backend .env (for MONGO_URL, DB_NAME)
load_dotenv(Path(__file__).resolve().parents[1] / ".env")

FIREBASE_WEB_API_KEY = "AIzaSyDCixx1uCV2yRXdtrxJvp6bYhaqshlbL3A"
SUPER_ADMIN_EMAIL = "admin@shritech.com"
SUPER_ADMIN_PASSWORD = "ShritechAdmin@2026"

_PUB = os.environ.get("REACT_APP_BACKEND_URL", "").rstrip("/")
_LOCAL = "http://localhost:8001"


def _resolve_base():
    if _PUB:
        try:
            r = requests.get(f"{_PUB}/api/health", timeout=5)
            if r.status_code == 200:
                return _PUB
        except Exception:
            pass
    return _LOCAL


BASE_URL = _resolve_base()


def _firebase_signin(email: str, password: str) -> str:
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key={FIREBASE_WEB_API_KEY}"
    r = requests.post(url, json={"email": email, "password": password, "returnSecureToken": True}, timeout=20)
    r.raise_for_status()
    return r.json()["idToken"]


def _firebase_signup(email: str, password: str) -> dict:
    url = f"https://identitytoolkit.googleapis.com/v1/accounts:signUp?key={FIREBASE_WEB_API_KEY}"
    r = requests.post(url, json={"email": email, "password": password, "returnSecureToken": True}, timeout=20)
    r.raise_for_status()
    return r.json()


@pytest.fixture(scope="session")
def base_url():
    assert BASE_URL, "REACT_APP_BACKEND_URL is not set"
    return BASE_URL


@pytest.fixture(scope="session")
def api_client():
    session = requests.Session()
    session.headers.update({"Content-Type": "application/json"})
    return session


@pytest.fixture(scope="session")
def super_admin_token():
    """Firebase ID token for the seeded super_admin user."""
    try:
        return _firebase_signin(SUPER_ADMIN_EMAIL, SUPER_ADMIN_PASSWORD)
    except Exception as e:
        pytest.skip(f"Could not get super admin token: {e}")


@pytest.fixture(scope="session")
def super_admin_headers(super_admin_token):
    return {"Authorization": f"Bearer {super_admin_token}", "Content-Type": "application/json"}


@pytest.fixture(scope="session")
def dairy_admin_user(api_client, base_url):
    """
    Create a Firebase user + auth_users DB entry with role=dairy_admin
    via /api/auth/register. Returns dict with token, uid, tenant_id, email.
    Cleanup at session end.
    """
    import firebase_admin
    from firebase_admin import credentials, auth as fb_auth
    from pymongo import MongoClient

    # Initialise Firebase admin SDK if not already (for cleanup)
    if not firebase_admin._apps:
        cred_path = str(Path(__file__).resolve().parents[1] / "firebase-admin.json")
        if os.path.exists(cred_path):
            firebase_admin.initialize_app(credentials.Certificate(cred_path))

    email = f"TEST_dairy_{uuid.uuid4().hex[:8]}@example.com"
    password = "TestPass@2026"

    # Sign up in Firebase first to obtain a token; backend register is idempotent
    signup = _firebase_signup(email, password)
    uid = signup["localId"]

    tenant_payload = {
        "user_data": {
            "email": email,
            "password": password,
            "name": "TEST Dairy Admin",
            "mobile": "9999999999",
            "role": "dairy_admin",
        },
        "tenant_data": {
            "dairy_name": "TEST Dairy",
            "owner_name": "TEST Owner",
            "email": email,
            "mobile": "9999999999",
            "address": "TEST Address",
            "city": "TEST City",
            "state": "TEST State",
            "pin_code": "123456",
        },
    }
    r = api_client.post(f"{base_url}/api/auth/register", json=tenant_payload, timeout=30)
    if r.status_code != 200:
        # cleanup firebase user before skipping
        try:
            fb_auth.delete_user(uid)
        except Exception:
            pass
        pytest.skip(f"Register failed: {r.status_code} {r.text}")
    data = r.json()
    tenant_id = data["tenant_id"]
    final_uid = data["uid"]

    # Fresh token (after potential Firebase user merge)
    id_token = _firebase_signin(email, password)

    info = {"email": email, "password": password, "uid": final_uid, "tenant_id": tenant_id, "token": id_token}
    yield info

    # ---- Teardown ----
    try:
        mongo = MongoClient(os.environ.get("MONGO_URL", "mongodb://localhost:27017"))
        db = mongo[os.environ.get("DB_NAME", "shritech_digital")]
        db.auth_users.delete_many({"uid": final_uid})
        db.tenants.delete_many({"tenant_id": tenant_id})
        mongo.close()
    except Exception:
        pass
    try:
        fb_auth.delete_user(final_uid)
    except Exception:
        pass


@pytest.fixture(scope="session")
def dairy_admin_headers(dairy_admin_user):
    return {"Authorization": f"Bearer {dairy_admin_user['token']}", "Content-Type": "application/json"}
