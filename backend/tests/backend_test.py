"""
Backend API tests for Shritech Digital SaaS app.
Tests endpoints that don't require Firebase/Razorpay/Resend credentials.
"""
import pytest
import uuid


# ---------- Health ----------
class TestHealth:
    def test_health_check(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/health", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("status") == "healthy"
        assert "timestamp" in data

    def test_root(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/", timeout=15)
        assert r.status_code == 200
        assert "message" in r.json()


# ---------- Subscriptions / Plans ----------
class TestPlans:
    def test_get_subscription_plans(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/subscriptions/plans", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "plans" in data
        plans = data["plans"]
        assert isinstance(plans, list)
        assert len(plans) >= 3, f"Expected at least 3 plans, got {len(plans)}"

        names = {p["name"] for p in plans}
        prices = {p["name"]: p["price"] for p in plans}
        assert {"Basic", "Super", "Enterprise"}.issubset(names), f"Missing plan(s); got {names}"
        assert prices["Basic"] == 100
        assert prices["Super"] == 500
        assert prices["Enterprise"] == 1000

        for p in plans:
            assert "_id" not in p, "MongoDB _id should be excluded"
            assert "plan_id" in p
            assert "features" in p and isinstance(p["features"], list)
            assert p.get("is_active") is True

    def test_super_admin_plans(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/super-admin/plans", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "plans" in data
        assert len(data["plans"]) >= 3
        for p in data["plans"]:
            assert "_id" not in p


# ---------- Super Admin (now auth-protected) ----------
class TestSuperAdmin:
    def test_stats(self, api_client, base_url, super_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/stats", timeout=15, headers=super_admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        for key in ["total_tenants", "active_subscriptions", "revenue_this_month", "new_signups_this_week"]:
            assert key in data, f"Missing key: {key}"
            assert isinstance(data[key], (int, float))

    def test_tenants_list(self, api_client, base_url, super_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/tenants", timeout=15, headers=super_admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "tenants" in data
        assert "count" in data
        assert isinstance(data["tenants"], list)
        for t in data["tenants"]:
            assert "_id" not in t

    def test_tenants_filter_with_search(self, api_client, base_url, super_admin_headers):
        r = api_client.get(
            f"{base_url}/api/super-admin/tenants?search=nonexistent_xyz",
            timeout=15, headers=super_admin_headers,
        )
        assert r.status_code == 200
        assert r.json()["count"] == 0

    def test_tenant_details_not_found(self, api_client, base_url, super_admin_headers):
        r = api_client.get(
            f"{base_url}/api/super-admin/tenants/nonexistent_tenant_id",
            timeout=15, headers=super_admin_headers,
        )
        assert r.status_code == 404

    def test_subscriptions_list(self, api_client, base_url, super_admin_headers):
        r = api_client.get(
            f"{base_url}/api/super-admin/subscriptions", timeout=15, headers=super_admin_headers
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "subscriptions" in data
        assert "count" in data
        assert isinstance(data["subscriptions"], list)

    def test_revenue_analytics(self, api_client, base_url, super_admin_headers):
        r = api_client.get(
            f"{base_url}/api/super-admin/revenue", timeout=15, headers=super_admin_headers
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert "total_revenue" in data
        assert "monthly_breakdown" in data
        assert isinstance(data["monthly_breakdown"], list)


# ---------- Payments ----------
class TestPayments:
    def test_create_order_validation_missing_fields(self, api_client, base_url):
        """Missing required fields should return 422"""
        r = api_client.post(f"{base_url}/api/payments/create-order", json={}, timeout=15)
        assert r.status_code == 422, f"Expected 422 validation error, got {r.status_code}: {r.text}"

    def test_create_order_with_test_keys_fails_gracefully(self, api_client, base_url):
        """With test Razorpay keys, Razorpay API call will fail. Should return 500 with proper detail."""
        payload = {
            "tenant_id": "TEST_tenant_payment",
            "amount": 1000,
            "payment_type": "setup"
        }
        r = api_client.post(f"{base_url}/api/payments/create-order", json=payload, timeout=20)
        # Either 500 (Razorpay failure) or 200 (if mocked). With invalid test keys, expect 500.
        assert r.status_code in (200, 500, 401, 400), f"Unexpected status: {r.status_code} - {r.text}"
        if r.status_code == 500:
            data = r.json()
            assert "detail" in data
            # Should be a proper error message, not blank
            assert len(str(data["detail"])) > 0


# ---------- Support Tickets ----------
class TestSupport:
    TEST_TENANT_ID = "TEST_tenant_support"

    def test_create_ticket(self, api_client, base_url):
        payload = {"subject": "TEST_Subject", "message": "TEST_Message body"}
        r = api_client.post(
            f"{base_url}/api/support/create-ticket?tenant_id={self.TEST_TENANT_ID}",
            json=payload, timeout=15
        )
        assert r.status_code == 200, r.text
        data = r.json()
        assert data.get("success") is True
        assert "ticket_id" in data
        assert isinstance(data["ticket_id"], str) and len(data["ticket_id"]) > 0

    def test_get_tickets_for_tenant(self, api_client, base_url):
        # First ensure at least one ticket exists
        payload = {"subject": f"TEST_{uuid.uuid4().hex[:6]}", "message": "TEST verify persistence"}
        create_r = api_client.post(
            f"{base_url}/api/support/create-ticket?tenant_id={self.TEST_TENANT_ID}",
            json=payload, timeout=15
        )
        assert create_r.status_code == 200
        created_ticket_id = create_r.json()["ticket_id"]

        r = api_client.get(f"{base_url}/api/support/tickets/{self.TEST_TENANT_ID}", timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "tickets" in data and "count" in data
        assert data["count"] >= 1
        # Verify the created ticket is in the list
        ids = [t["ticket_id"] for t in data["tickets"]]
        assert created_ticket_id in ids
        # Each ticket should not expose _id
        for t in data["tickets"]:
            assert "_id" not in t
            assert t["tenant_id"] == self.TEST_TENANT_ID

    def test_get_tickets_empty_for_unknown_tenant(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/support/tickets/NONEXISTENT_tenant_xyz", timeout=15)
        assert r.status_code == 200
        assert r.json()["count"] == 0


# ---------- Subscriptions for tenant (not found case) ----------
class TestSubscriptions:
    def test_current_subscription_not_found(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/subscriptions/current/NONEXISTENT_tenant", timeout=15)
        assert r.status_code == 404

    def test_subscription_history_empty(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/subscriptions/history/NONEXISTENT_tenant", timeout=15)
        assert r.status_code == 200
        data = r.json()
        assert "payments" in data
        assert data["count"] == 0


# ---------- CORS ----------
class TestCORS:
    def test_cors_headers(self, api_client, base_url):
        r = api_client.options(
            f"{base_url}/api/health",
            headers={
                "Origin": "https://example.com",
                "Access-Control-Request-Method": "GET",
            }, timeout=15
        )
        # CORS preflight should succeed
        assert r.status_code in (200, 204), f"CORS preflight failed: {r.status_code}"
        assert "access-control-allow-origin" in {k.lower() for k in r.headers.keys()}
