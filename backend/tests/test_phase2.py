"""
Phase 2 verification tests: Authentication, RBAC, and core CRUD endpoints.
"""

from tests.conftest import get_auth_headers


def test_health_and_root(client):
    assert client.get("/health").status_code == 200
    assert client.get("/").json()["name"] == "NovaRetail Intelligence Platform"


def test_register_login_refresh_and_me(client):
    reg = client.post(
        "/api/v1/auth/register",
        json={
            "email": "newuser@novaretail.com",
            "password": "StrongPassword123!",
            "full_name": "New Analyst",
            "role": "analyst",
        },
    )
    assert reg.status_code == 201
    assert reg.json()["data"]["role"] == "analyst"

    login = client.post(
        "/api/v1/auth/login/json",
        json={"email": "newuser@novaretail.com", "password": "StrongPassword123!"},
    )
    assert login.status_code == 200
    tokens = login.json()["data"]

    me = client.get(
        "/api/v1/auth/me",
        headers={"Authorization": f"Bearer {tokens['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["data"]["email"] == "newuser@novaretail.com"

    refreshed = client.post(
        "/api/v1/auth/refresh",
        json={"refresh_token": tokens["refresh_token"]},
    )
    assert refreshed.status_code == 200
    assert "access_token" in refreshed.json()["data"]


def test_rbac_enforcement(client):
    analyst_headers = get_auth_headers(client, "analyst@novaretail.com", "AnalystPassword123!")
    manager_headers = get_auth_headers(client, "manager@novaretail.com", "ManagerPassword123!")

    # Analyst cannot create categories or adjust inventory
    assert client.post(
        "/api/v1/products/categories",
        json={"name": "Peripherals"},
        headers=analyst_headers,
    ).status_code == 403

    assert client.get("/api/v1/purchase-orders", headers=analyst_headers).status_code == 403

    # Manager cannot create categories (admin-only), but can view purchase orders
    assert client.post(
        "/api/v1/products/categories",
        json={"name": "Peripherals"},
        headers=manager_headers,
    ).status_code == 403
    assert client.get("/api/v1/purchase-orders", headers=manager_headers).status_code == 200


def test_full_crud_flow(client):
    admin_headers = get_auth_headers(client, "admin@novaretail.com", "AdminPassword123!")
    manager_headers = get_auth_headers(client, "manager@novaretail.com", "ManagerPassword123!")

    # 1. Category
    cat_resp = client.post(
        "/api/v1/products/categories",
        json={"name": "Peripherals", "description": "Computer accessories"},
        headers=admin_headers,
    )
    assert cat_resp.status_code == 201
    cat_id = cat_resp.json()["data"]["id"]

    # 2. Product
    prod_resp = client.post(
        "/api/v1/products",
        json={
            "sku": "WM-001",
            "name": "Wireless Mouse",
            "category_id": cat_id,
            "unit_price": 29.99,
            "cost_price": 14.50,
            "min_order_qty": 10,
        },
        headers=admin_headers,
    )
    assert prod_resp.status_code == 201
    prod_id = prod_resp.json()["data"]["id"]

    # 3. Supplier + link
    sup_resp = client.post(
        "/api/v1/suppliers",
        json={"name": "TechSupply Co", "lead_time_days": 7},
        headers=admin_headers,
    )
    assert sup_resp.status_code == 201
    sup_id = sup_resp.json()["data"]["id"]

    link_resp = client.post(
        "/api/v1/suppliers/link-product",
        json={
            "product_id": prod_id,
            "supplier_id": sup_id,
            "supply_price": 14.50,
            "is_primary": True,
        },
        headers=admin_headers,
    )
    assert link_resp.status_code == 201

    # 4. Inventory adjustment (manager role)
    adj_resp = client.post(
        "/api/v1/inventory/adjust",
        json={
            "product_id": prod_id,
            "warehouse_id": 1,
            "quantity_change": 120,
            "reason": "Initial stock count",
        },
        headers=manager_headers,
    )
    assert adj_resp.status_code == 200
    assert adj_resp.json()["data"]["quantity_on_hand"] == 120

    # Verify stock movement created
    mov_resp = client.get(f"/api/v1/inventory/movements?product_id={prod_id}", headers=manager_headers)
    assert mov_resp.status_code == 200
    assert mov_resp.json()["meta"]["total"] == 1

    # 5. Purchase Order & Sales Order
    po_resp = client.post(
        "/api/v1/purchase-orders",
        json={
            "supplier_id": sup_id,
            "warehouse_id": 1,
            "order_date": "2026-12-17",
            "items": [{"product_id": prod_id, "quantity": 50, "unit_price": 14.50}],
        },
        headers=manager_headers,
    )
    assert po_resp.status_code == 201
    assert po_resp.json()["data"]["total_amount"] == 725.0

    so_resp = client.post(
        "/api/v1/sales-orders",
        json={
            "customer_id": 1,
            "warehouse_id": 1,
            "order_date": "2026-12-17",
            "items": [{"product_id": prod_id, "quantity": 10, "unit_price": 29.99, "discount": 10}],
        },
        headers=manager_headers,
    )
    assert so_resp.status_code == 201
    assert so_resp.json()["data"]["total_amount"] == 269.91

    # 6. Product detail & Dashboard summary
    detail = client.get(f"/api/v1/products/{prod_id}", headers=admin_headers)
    assert detail.status_code == 200
    assert detail.json()["data"]["total_stock"] == 120
    assert detail.json()["data"]["primary_supplier"] == "TechSupply Co"

    summary = client.get("/api/v1/dashboard/summary", headers=admin_headers)
    assert summary.status_code == 200
    assert summary.json()["data"]["total_products"] == 1
    assert summary.json()["data"]["total_stock_units"] == 120
