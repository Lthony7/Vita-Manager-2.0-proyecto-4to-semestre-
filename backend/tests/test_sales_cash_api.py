from uuid import uuid4

from app.core.security import create_access_token


def _headers(user_id, membership_id, settings):
    token, _ = create_access_token(user_id=user_id, membership_id=membership_id, settings=settings)
    return {"Authorization": f"Bearer {token}"}


def _ready_sale(client, identity_data, settings):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    customer = client.post(
        "/api/v1/clients", headers=headers, json={"full_name": "Cliente de ventas"}
    ).json()
    product = client.post(
        "/api/v1/products",
        headers=headers,
        json={"name": "Arroz 1 kg", "sale_price": "2.35"},
    ).json()
    client.post(
        f"/api/v1/products/{product['id']}/movements",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "branch_id": str(identity_data["branch_a"]),
            "movement_type": "entry",
            "quantity_delta": 8,
            "reason": "Inventario inicial",
        },
    ).raise_for_status()
    return headers, customer, product


def test_sale_is_idempotent_and_updates_stock_transactionally(client, identity_data, settings):
    headers, customer, product = _ready_sale(client, identity_data, settings)
    payload = {
        "branch_id": str(identity_data["branch_a"]),
        "client_id": customer["id"],
        "lines": [
            {"product_id": product["id"], "quantity": 2},
            {"product_id": product["id"], "quantity": 1},
        ],
        "notes": "Pedido mostrador",
    }
    sale_headers = {**headers, "Idempotency-Key": "sale-register-001"}
    created = client.post("/api/v1/sales", headers=sale_headers, json=payload)
    assert created.status_code == 201
    sale = created.json()
    assert sale["total"] == "7.05"
    assert sale["lines"][0]["quantity"] == 3
    assert sale["status"] == "pending"

    retried = client.post("/api/v1/sales", headers=sale_headers, json=payload)
    assert retried.status_code == 201
    assert retried.json()["id"] == sale["id"]
    catalog = client.get("/api/v1/products", headers=headers).json()
    assert catalog[0]["stock"] == 5


def test_sale_payment_and_cash_close_are_atomic_and_track_cash_only(
    client, identity_data, settings
):
    headers, customer, product = _ready_sale(client, identity_data, settings)
    opened = client.post(
        "/api/v1/cash-sessions",
        headers=headers,
        json={"branch_id": str(identity_data["branch_a"]), "opening_cash": "20.00"},
    )
    assert opened.status_code == 201
    session = opened.json()
    sale = client.post(
        "/api/v1/sales",
        headers={**headers, "Idempotency-Key": "sale-register-002"},
        json={
            "branch_id": str(identity_data["branch_a"]),
            "client_id": customer["id"],
            "lines": [{"product_id": product["id"], "quantity": 2}],
        },
    ).json()

    first_payment = client.post(
        f"/api/v1/sales/{sale['id']}/payments",
        headers={**headers, "Idempotency-Key": "payment-first-001"},
        json={"amount": "2.00", "method": "cash"},
    )
    assert first_payment.status_code == 201
    first_retry = client.post(
        f"/api/v1/sales/{sale['id']}/payments",
        headers={**headers, "Idempotency-Key": "payment-first-001"},
        json={"amount": "2.00", "method": "cash"},
    )
    assert first_retry.json()["id"] == first_payment.json()["id"]

    remaining = client.post(
        f"/api/v1/sales/{sale['id']}/payments",
        headers={**headers, "Idempotency-Key": "payment-final-001"},
        json={"amount": "2.70", "method": "transfer"},
    )
    assert remaining.status_code == 201
    detail = client.get(f"/api/v1/sales/{sale['id']}", headers=headers).json()
    assert detail["status"] == "paid"
    assert detail["balance_due"] == "0.00"

    closed = client.post(
        f"/api/v1/cash-sessions/{session['id']}/close",
        headers=headers,
        json={"counted_cash": "22.00"},
    )
    assert closed.status_code == 200
    assert closed.json()["expected_cash"] == "22.00"
    assert closed.json()["difference"] == "0.00"


def test_sale_and_cash_cannot_cross_company_or_branch(client, identity_data, settings):
    headers, customer, product = _ready_sale(client, identity_data, settings)
    other_company = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    response = client.post(
        "/api/v1/sales",
        headers={**other_company, "Idempotency-Key": "sale-cross-tenant"},
        json={
            "branch_id": str(identity_data["branch_a"]),
            "client_id": customer["id"],
            "lines": [{"product_id": product["id"], "quantity": 1}],
        },
    )
    assert response.status_code == 403


def test_purchase_receives_stock_and_supplier_payment_records_cash_outflow(
    client, identity_data, settings
):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    supplier = client.post(
        "/api/v1/suppliers",
        headers=headers,
        json={"name": "Distribuidora de prueba"},
    )
    assert supplier.status_code == 201
    product = client.post(
        "/api/v1/products",
        headers=headers,
        json={"name": "Producto de compra", "sale_price": "3.00"},
    ).json()
    purchase_headers = {**headers, "Idempotency-Key": "purchase-register-001"}
    payload = {
        "branch_id": str(identity_data["branch_a"]),
        "supplier_id": supplier.json()["id"],
        "lines": [{"product_id": product["id"], "quantity": 5, "unit_cost": "1.20"}],
    }
    created = client.post("/api/v1/purchases", headers=purchase_headers, json=payload)
    assert created.status_code == 201
    purchase = created.json()
    assert purchase["total"] == "6.00"
    assert purchase["balance_due"] == "6.00"
    assert (
        client.post("/api/v1/purchases", headers=purchase_headers, json=payload).json()["id"]
        == purchase["id"]
    )
    assert client.get("/api/v1/products", headers=headers).json()[0]["stock"] == 5

    cash = client.post(
        "/api/v1/cash-sessions",
        headers=headers,
        json={"branch_id": str(identity_data["branch_a"]), "opening_cash": "20.00"},
    ).json()
    payment = client.post(
        f"/api/v1/purchases/{purchase['id']}/payments",
        headers={**headers, "Idempotency-Key": "purchase-payment-001"},
        json={"amount": "2.00", "method": "cash"},
    )
    assert payment.status_code == 201
    cash_state = client.get(f"/api/v1/cash-sessions/{cash['id']}/movements", headers=headers).json()
    assert cash_state[0]["movement_type"] == "expense"
    assert cash_state[0]["amount"] == "2.00"
    detail = client.get(f"/api/v1/purchases/{purchase['id']}", headers=headers).json()
    assert detail["amount_paid"] == "2.00"
    assert detail["balance_due"] == "4.00"


def test_expense_records_receipt_and_cash_movement_idempotently(client, identity_data, settings):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    session = client.post(
        "/api/v1/cash-sessions",
        headers=headers,
        json={"branch_id": str(identity_data["branch_a"]), "opening_cash": "50.00"},
    ).json()
    expense_headers = {**headers, "Idempotency-Key": "expense-record-001"}
    payload = {
        "branch_id": str(identity_data["branch_a"]),
        "category": "Servicios",
        "description": "Pago de electricidad",
        "amount": "12.50",
        "payment_method": "cash",
        "receipt_reference": "FAC-123",
    }
    created = client.post("/api/v1/expenses", headers=expense_headers, json=payload)
    assert created.status_code == 201
    assert created.json()["receipt_reference"] == "FAC-123"
    retried = client.post("/api/v1/expenses", headers=expense_headers, json=payload)
    assert retried.json()["id"] == created.json()["id"]
    movements = client.get(
        f"/api/v1/cash-sessions/{session['id']}/movements", headers=headers
    ).json()
    assert len(movements) == 1
    assert movements[0]["movement_type"] == "expense"
    assert movements[0]["affects_cash"] is True

    closed = client.post(
        f"/api/v1/cash-sessions/{session['id']}/close",
        headers=headers,
        json={"counted_cash": "37.50"},
    )
    assert closed.json()["expected_cash"] == "37.50"


def test_dashboard_summary_uses_only_authenticated_company_data(client, identity_data, settings):
    headers, customer, product = _ready_sale(client, identity_data, settings)
    created = client.post(
        "/api/v1/sales",
        headers={**headers, "Idempotency-Key": "dashboard-sale-001"},
        json={
            "branch_id": str(identity_data["branch_a"]),
            "client_id": customer["id"],
            "lines": [{"product_id": product["id"], "quantity": 2}],
        },
    )
    assert created.status_code == 201
    summary = client.get("/api/v1/dashboard/summary", headers=headers)
    assert summary.status_code == 200
    assert summary.json()["today_sales"] == "4.70"
    assert summary.json()["receivables"] == "4.70"
    assert summary.json()["active_clients"] == 1

    other_company = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    other_summary = client.get("/api/v1/dashboard/summary", headers=other_company)
    assert other_summary.status_code == 200
    assert other_summary.json()["today_sales"] == "0.00"
    assert other_summary.json()["receivables"] == "0.00"
