"""
Integration tests for Shritech Digital - exercise REAL Firebase, Razorpay, Resend.
- Firebase Admin SDK: user creation/lookup via /api/auth/register, /api/auth/user/{uid}
- Razorpay (test keys): real order creation via /api/payments/create-order
- Resend: collector invite email via /api/collectors/create
Created Firebase users are cleaned up via firebase_admin.auth.delete_user.
"""
import os
import sys
import time
import uuid
import pytest
import requests
from pathlib import Path

# Make backend package importable so we can clean up Firebase users directly
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


@pytest.fixture(scope="module")
def firebase_admin_mod():
    """Initialize a stand-alone firebase admin app to allow cleanup."""
    import firebase_admin
    from firebase_admin import credentials, auth as firebase_auth
    cred_path = os.environ.get("FIREBASE_ADMIN_CREDENTIALS", "/app/backend/firebase-admin.json")
    if not firebase_admin._apps:
        cred = credentials.Certificate(cred_path)
        firebase_admin.initialize_app(cred)
    return firebase_auth


@pytest.fixture
def created_uids(firebase_admin_mod):
    """Track Firebase UIDs created during a test and delete them after."""
    uids = []
    yield uids
    for uid in uids:
        try:
            firebase_admin_mod.delete_user(uid)
        except Exception as e:
            print(f"[cleanup] failed to delete uid {uid}: {e}")


# ---------- Firebase: register + lookup ----------
class TestFirebaseAuth:
    def test_register_creates_firebase_user_and_persists(self, api_client, base_url, created_uids):
        unique = f"test+{uuid.uuid4().hex[:8]}@example.com"
        payload = {
            "user_data": {
                "email": unique,
                "password": "TestPass@12345",
                "name": "TEST Owner",
                "mobile": "9999999999"
            },
            "tenant_data": {
                "dairy_name": "TEST Dairy",
                "owner_name": "TEST Owner",
                "email": unique,
                "mobile": "9999999999",
                "address": "TEST Addr",
                "city": "TEST City",
                "state": "TEST State",
                "pin_code": "560001"
            }
        }
        r = api_client.post(f"{base_url}/api/auth/register", json=payload, timeout=30)
        assert r.status_code == 200, f"register failed: {r.status_code} {r.text}"
        data = r.json()
        assert data.get("success") is True
        assert "uid" in data and isinstance(data["uid"], str) and len(data["uid"]) > 0
        assert "tenant_id" in data and isinstance(data["tenant_id"], str)
        created_uids.append(data["uid"])

        # GET /api/auth/user/{uid} -> verify persistence
        g = api_client.get(f"{base_url}/api/auth/user/{data['uid']}", timeout=15)
        assert g.status_code == 200, g.text
        user = g.json()
        assert "_id" not in user
        assert user["uid"] == data["uid"]
        assert user["email"] == unique
        assert user["tenant_id"] == data["tenant_id"]
        assert user["role"] == "dairy_admin"
        assert user["is_active"] is True

    def test_register_duplicate_email_returns_400(self, api_client, base_url, created_uids):
        unique = f"test+{uuid.uuid4().hex[:8]}@example.com"
        payload = {
            "user_data": {"email": unique, "password": "TestPass@12345", "name": "Dup", "mobile": "9999999998"},
            "tenant_data": {
                "dairy_name": "TEST Dup", "owner_name": "Dup", "email": unique, "mobile": "9999999998",
                "address": "A", "city": "C", "state": "S", "pin_code": "560001"
            }
        }
        r1 = api_client.post(f"{base_url}/api/auth/register", json=payload, timeout=30)
        assert r1.status_code == 200, r1.text
        created_uids.append(r1.json()["uid"])

        # Second register with same email is now intentionally idempotent (returns 200
        # with "User already registered"). This supports the front-end flow where
        # Firebase user is created client-side, then backend register is called.
        r2 = api_client.post(f"{base_url}/api/auth/register", json=payload, timeout=30)
        assert r2.status_code == 200, f"Expected idempotent 200, got {r2.status_code}: {r2.text}"
        body = r2.json()
        assert body.get("success") is True
        assert "already registered" in body.get("message", "").lower()
        assert body.get("uid") == r1.json()["uid"]

    def test_get_user_not_found(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/auth/user/nonexistent_uid_xyz_{uuid.uuid4().hex[:6]}", timeout=15)
        assert r.status_code == 404


# ---------- Razorpay: real order creation with test keys ----------
class TestRazorpayOrder:
    def test_create_order_returns_real_razorpay_order_id(self, api_client, base_url):
        payload = {"tenant_id": "TEST_tenant_pay", "amount": 1000, "payment_type": "setup"}
        r = api_client.post(f"{base_url}/api/payments/create-order", json=payload, timeout=30)
        assert r.status_code == 200, f"order create failed: {r.status_code} {r.text}"
        data = r.json()
        assert data.get("success") is True
        # Razorpay order IDs start with 'order_'
        assert data.get("order_id", "").startswith("order_"), f"Got order_id: {data.get('order_id')}"
        assert data["amount"] == 100000  # 1000 INR in paise
        assert data["currency"] == "INR"
        assert data["key_id"].startswith("rzp_test_"), f"Key id should be test mode: {data['key_id']}"

    def test_create_order_subscription(self, api_client, base_url):
        payload = {"tenant_id": "TEST_tenant_pay2", "amount": 500, "payment_type": "subscription"}
        r = api_client.post(f"{base_url}/api/payments/create-order", json=payload, timeout=30)
        assert r.status_code == 200, r.text
        d = r.json()
        assert d["order_id"].startswith("order_")
        assert d["amount"] == 50000


# ---------- Razorpay: verify with invalid signature ----------
class TestRazorpayVerify:
    def test_verify_invalid_signature_returns_400(self, api_client, base_url):
        # Create an order first so the order_id exists in DB
        co = api_client.post(
            f"{base_url}/api/payments/create-order",
            json={"tenant_id": "TEST_verify_tenant", "amount": 100, "payment_type": "setup"},
            timeout=30,
        )
        assert co.status_code == 200, co.text
        order_id = co.json()["order_id"]

        # Submit a clearly invalid signature
        params = {
            "order_id": order_id,
            "payment_id": f"pay_TEST_{uuid.uuid4().hex[:10]}",
            "signature": "deadbeef_invalid_signature",
        }
        r = api_client.post(f"{base_url}/api/payments/verify", params=params, timeout=15)
        assert r.status_code == 400, f"Expected 400 invalid sig, got {r.status_code}: {r.text}"
        assert "signature" in r.json().get("detail", "").lower()


# ---------- Collectors: Firebase user creation + Resend email ----------
class TestCollectors:
    def test_create_collector_creates_firebase_user(self, api_client, base_url, firebase_admin_mod, created_uids, dairy_admin_headers):
        unique = f"collector+{uuid.uuid4().hex[:8]}@example.com"
        tenant_id = "TEST_collector_tenant"
        payload = {"name": "TEST Collector", "email": unique, "mobile": "9999111122"}
        r = api_client.post(
            f"{base_url}/api/collectors/create?tenant_id={tenant_id}",
            json=payload, timeout=45, headers=dairy_admin_headers,
        )
        assert r.status_code == 200, f"collector create failed: {r.status_code} {r.text}"
        data = r.json()
        assert data.get("success") is True
        coll = data["collector"]
        assert coll["email"] == unique
        assert coll["name"] == "TEST Collector"
        assert "uid" in coll and len(coll["uid"]) > 0
        assert "temp_password" in coll and coll["temp_password"].startswith("Dairy@")
        created_uids.append(coll["uid"])

        # Confirm Firebase has the user
        fb_user = firebase_admin_mod.get_user(coll["uid"])
        assert fb_user.email == unique
        assert fb_user.display_name == "TEST Collector"

        # List collectors for tenant should include this one
        l = api_client.get(f"{base_url}/api/collectors/list/{tenant_id}", timeout=15, headers=dairy_admin_headers)
        assert l.status_code == 200, l.text
        listed = l.json()
        assert listed["count"] >= 1
        emails = [c["email"] for c in listed["collectors"]]
        assert unique in emails
        for c in listed["collectors"]:
            assert "_id" not in c

    def test_create_collector_duplicate_email_returns_400(self, api_client, base_url, created_uids, dairy_admin_headers):
        unique = f"collector+{uuid.uuid4().hex[:8]}@example.com"
        tenant_id = "TEST_collector_dup_tenant"
        payload = {"name": "Dup Collector", "email": unique, "mobile": "9999111133"}
        r1 = api_client.post(
            f"{base_url}/api/collectors/create?tenant_id={tenant_id}",
            json=payload, timeout=45, headers=dairy_admin_headers,
        )
        assert r1.status_code == 200, r1.text
        created_uids.append(r1.json()["collector"]["uid"])

        r2 = api_client.post(
            f"{base_url}/api/collectors/create?tenant_id={tenant_id}",
            json=payload, timeout=30, headers=dairy_admin_headers,
        )
        assert r2.status_code == 400, f"Expected 400 duplicate, got {r2.status_code}: {r2.text}"
