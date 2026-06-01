"""
Tests for Firebase auth middleware on /api/super-admin/*, /api/collectors/*,
and /api/tenants/profile/* endpoints.

For each protected endpoint we verify:
  - 401 when no token is provided
  - 403 when token belongs to a user without the required role (dairy_admin trying super_admin endpoints, etc.)
  - 200 (or expected success-class) when called with proper role token.
"""
import uuid
import pytest


# --------- /api/super-admin/* (require super_admin) ---------
class TestSuperAdminAuth:
    def test_stats_no_token(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/super-admin/stats", timeout=15, headers={})
        # Explicitly drop default session auth
        api_client.headers.pop("Authorization", None)
        r = api_client.get(f"{base_url}/api/super-admin/stats", timeout=15)
        assert r.status_code in (401, 403), r.text

    def test_stats_wrong_role(self, api_client, base_url, dairy_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/stats", timeout=15, headers=dairy_admin_headers)
        assert r.status_code == 403, r.text

    def test_stats_super_admin(self, api_client, base_url, super_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/stats", timeout=15, headers=super_admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        for key in ("total_tenants", "active_subscriptions", "revenue_this_month", "new_signups_this_week"):
            assert key in data

    def test_tenants_list_no_token(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/super-admin/tenants", timeout=15)
        assert r.status_code in (401, 403)

    def test_tenants_list_wrong_role(self, api_client, base_url, dairy_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/tenants", timeout=15, headers=dairy_admin_headers)
        assert r.status_code == 403

    def test_tenants_list_super_admin(self, api_client, base_url, super_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/tenants", timeout=15, headers=super_admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "tenants" in data and "count" in data

    def test_tenant_details_super_admin(self, api_client, base_url, super_admin_headers, dairy_admin_user):
        # Use the real tenant created via fixture
        tid = dairy_admin_user["tenant_id"]
        r = api_client.get(f"{base_url}/api/super-admin/tenants/{tid}", timeout=15, headers=super_admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "tenant" in data
        assert data["tenant"]["tenant_id"] == tid

    def test_tenant_details_no_token(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/super-admin/tenants/anything", timeout=15)
        assert r.status_code in (401, 403)

    def test_subscriptions_no_token(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/super-admin/subscriptions", timeout=15)
        assert r.status_code in (401, 403)

    def test_subscriptions_super_admin(self, api_client, base_url, super_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/subscriptions", timeout=15, headers=super_admin_headers)
        assert r.status_code == 200
        data = r.json()
        assert "subscriptions" in data and "count" in data

    def test_revenue_no_token(self, api_client, base_url):
        r = api_client.get(f"{base_url}/api/super-admin/revenue", timeout=15)
        assert r.status_code in (401, 403)

    def test_revenue_super_admin(self, api_client, base_url, super_admin_headers):
        r = api_client.get(f"{base_url}/api/super-admin/revenue", timeout=15, headers=super_admin_headers)
        assert r.status_code == 200
        data = r.json()
        assert "total_revenue" in data and "monthly_breakdown" in data

    def test_plans_get_public(self, api_client, base_url):
        """GET /api/super-admin/plans is intentionally public (no auth dep)."""
        r = api_client.get(f"{base_url}/api/super-admin/plans", timeout=15)
        assert r.status_code == 200
        assert "plans" in r.json()

    def test_update_tenant_status_no_token(self, api_client, base_url, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.put(f"{base_url}/api/super-admin/tenants/{tid}/status?status=active", timeout=15)
        assert r.status_code in (401, 403)

    def test_update_tenant_status_wrong_role(self, api_client, base_url, dairy_admin_headers, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.put(
            f"{base_url}/api/super-admin/tenants/{tid}/status?status=active",
            timeout=15, headers=dairy_admin_headers
        )
        assert r.status_code == 403

    def test_update_tenant_status_super_admin(self, api_client, base_url, super_admin_headers, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.put(
            f"{base_url}/api/super-admin/tenants/{tid}/status?status=active",
            timeout=15, headers=super_admin_headers
        )
        # 200 success, or 404 if no change to make (already active)
        assert r.status_code in (200, 404), r.text


# --------- /api/tenants/profile/* (auth required, PUT requires dairy_admin) ---------
class TestTenantsAuth:
    def test_get_profile_no_token(self, api_client, base_url, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.get(f"{base_url}/api/tenants/profile/{tid}", timeout=15)
        assert r.status_code in (401, 403)

    def test_get_profile_with_auth(self, api_client, base_url, dairy_admin_headers, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.get(f"{base_url}/api/tenants/profile/{tid}", timeout=15, headers=dairy_admin_headers)
        assert r.status_code == 200, r.text
        assert r.json()["tenant_id"] == tid

    def test_put_profile_no_token(self, api_client, base_url, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.put(f"{base_url}/api/tenants/profile/{tid}", json={"dairy_name": "X"}, timeout=15)
        assert r.status_code in (401, 403)

    def test_put_profile_dairy_admin(self, api_client, base_url, dairy_admin_headers, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        new_name = f"TEST Updated {uuid.uuid4().hex[:6]}"
        r = api_client.put(
            f"{base_url}/api/tenants/profile/{tid}",
            json={"dairy_name": new_name}, timeout=15, headers=dairy_admin_headers
        )
        assert r.status_code == 200, r.text
        # Verify persistence
        g = api_client.get(f"{base_url}/api/tenants/profile/{tid}", timeout=15, headers=dairy_admin_headers)
        assert g.status_code == 200
        assert g.json()["dairy_name"] == new_name


# --------- /api/collectors/* (require dairy_admin) ---------
class TestCollectorsAuth:
    def test_list_no_token(self, api_client, base_url, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.get(f"{base_url}/api/collectors/list/{tid}", timeout=15)
        assert r.status_code in (401, 403)

    def test_list_with_dairy_admin(self, api_client, base_url, dairy_admin_headers, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        r = api_client.get(f"{base_url}/api/collectors/list/{tid}", timeout=15, headers=dairy_admin_headers)
        assert r.status_code == 200, r.text
        data = r.json()
        assert "collectors" in data and "count" in data

    def test_create_collector_no_token(self, api_client, base_url, dairy_admin_user):
        tid = dairy_admin_user["tenant_id"]
        payload = {"name": "TEST Coll", "email": "TEST_coll@example.com", "mobile": "1112223333"}
        r = api_client.post(f"{base_url}/api/collectors/create?tenant_id={tid}", json=payload, timeout=15)
        assert r.status_code in (401, 403)


# --------- /api/auth/register and /api/auth/verify-token body shapes ---------
class TestAuthEndpoints:
    def test_register_request_body_shape(self, api_client, base_url):
        """Passing flat (non-nested) body should yield 422 validation error."""
        r = api_client.post(f"{base_url}/api/auth/register", json={"email": "x@y.z"}, timeout=15)
        assert r.status_code == 422, r.text

    def test_register_idempotent(self, api_client, base_url, dairy_admin_user):
        """Re-registering existing email should succeed with 'already registered' message."""
        payload = {
            "user_data": {
                "email": dairy_admin_user["email"],
                "password": dairy_admin_user["password"],
                "name": "TEST",
                "mobile": "9999999999",
                "role": "dairy_admin",
            },
            "tenant_data": {
                "dairy_name": "TEST",
                "owner_name": "TEST",
                "email": dairy_admin_user["email"],
                "mobile": "9999999999",
                "address": "x",
                "city": "x",
                "state": "x",
                "pin_code": "123456",
            },
        }
        r = api_client.post(f"{base_url}/api/auth/register", json=payload, timeout=30)
        assert r.status_code == 200, r.text
        assert r.json()["uid"] == dairy_admin_user["uid"]

    def test_verify_token_body_validation(self, api_client, base_url):
        """Missing token field should 422."""
        r = api_client.post(f"{base_url}/api/auth/verify-token", json={}, timeout=15)
        assert r.status_code == 422

    def test_verify_token_invalid(self, api_client, base_url):
        r = api_client.post(f"{base_url}/api/auth/verify-token", json={"token": "not-a-valid-token"}, timeout=15)
        assert r.status_code == 401

    def test_verify_token_valid_super_admin(self, api_client, base_url, super_admin_token):
        r = api_client.post(f"{base_url}/api/auth/verify-token", json={"token": super_admin_token}, timeout=15)
        assert r.status_code == 200, r.text
        data = r.json()
        assert data["success"] is True
        assert data["user"]["role"] == "super_admin"
        assert "_id" not in data["user"]
