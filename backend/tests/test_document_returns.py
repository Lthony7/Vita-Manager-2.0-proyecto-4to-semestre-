from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from uuid import uuid4

import pytest
from test_sales_cash_api import _headers


def prepared_document(client, settings, identity_data, kind):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    branch = str(identity_data["branch_a"])
    client.post(
        "/api/v1/cash-sessions",
        headers=headers,
        json={"branch_id": branch, "opening_cash": "100.00"},
    ).raise_for_status()
    supplier = client.post("/api/v1/suppliers", headers=headers, json={"name": "Proveedor"}).json()
    customer = client.post("/api/v1/clients", headers=headers, json={"full_name": "Cliente"}).json()
    product = client.post(
        "/api/v1/products", headers=headers, json={"name": "Producto", "sale_price": "5.00"}
    ).json()
    purchase = client.post(
        "/api/v1/purchases",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "branch_id": branch,
            "supplier_id": supplier["id"],
            "due_date": "2026-12-15",
            "lines": [{"product_id": product["id"], "quantity": 10, "unit_cost": "2.00"}],
        },
    ).json()
    document = purchase
    if kind == "sales":
        document = client.post(
            "/api/v1/sales",
            headers={**headers, "Idempotency-Key": str(uuid4())},
            json={
                "branch_id": branch,
                "client_id": customer["id"],
                "due_date": "2026-12-15",
                "lines": [{"product_id": product["id"], "quantity": 5}],
            },
        ).json()
    return headers, document, product, customer


@pytest.mark.parametrize("kind", ["purchases", "sales"])
def test_partial_return_refund_and_cancellation_preserve_document(
    client, settings, identity_data, kind
):
    headers, doc, product, _ = prepared_document(client, settings, identity_data, kind)
    path = f"/api/v1/{kind}/{doc['id']}"
    client.post(
        path + "/payments",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={"amount": doc["total"], "method": "cash"},
    ).raise_for_status()
    key = {**headers, "Idempotency-Key": "partial-return-key"}
    payload = {
        "reason": "Mercadería devuelta documentada",
        "lines": [{"line_id": doc["lines"][0]["id"], "quantity": 3}],
    }
    returned = client.post(path + "/returns", headers=key, json=payload)
    assert returned.status_code == 201, returned.text
    assert (
        client.post(path + "/returns", headers=key, json=payload).json()["id"]
        == returned.json()["id"]
    )
    detail = client.get(path, headers=headers).json()
    expected = Decimal("6.00") if kind == "purchases" else Decimal("15.00")
    assert Decimal(detail["credit_balance"]) == expected
    assert detail["total"] == doc["total"] and detail["balance_due"] == "0.00"
    assert detail["lines"][0]["returned_quantity"] == 3
    assert detail["due_date"] == "2026-12-15"
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    for endpoint in ("returns", "settlements"):
        assert client.get(path + "/" + endpoint, headers=other).status_code == 404
    refund_key = {**headers, "Idempotency-Key": "refund-return-key"}
    refund = client.post(
        path + "/refunds", headers=refund_key, json={"amount": "1.00", "method": "cash"}
    )
    assert refund.status_code == 201, refund.text
    assert (
        client.post(
            path + "/refunds", headers=refund_key, json={"amount": "1.00", "method": "cash"}
        ).json()["id"]
        == refund.json()["id"]
    )
    assert (
        client.post(
            path + "/refunds",
            headers={**headers, "Idempotency-Key": str(uuid4())},
            json={"amount": str(expected), "method": "cash"},
        ).status_code
        == 409
    )
    cancellation = client.post(
        path + "/returns",
        headers={**headers, "Idempotency-Key": "cancel-rest-key"},
        json={"reason": "Anular el saldo restante", "is_cancellation": True},
    )
    assert cancellation.status_code == 201, cancellation.text
    detail = client.get(path, headers=headers).json()
    assert detail["status"] == "void" and detail["net_total"] == "0.00"
    assert Decimal(detail["credit_balance"]) == Decimal(doc["total"]) - 1
    history = client.get(path + "/settlements", headers=headers).json()
    assert len(history["payments"]) == 1 and len(history["refunds"]) == 1
    stock = client.get(f"/api/v1/products/{product['id']}/stock", headers=headers).json()[0]
    assert stock["quantity"] == (0 if kind == "purchases" else 10)


def test_supplier_return_with_consumed_stock_rolls_back_everything(client, settings, identity_data):
    headers, doc, product, customer = prepared_document(
        client, settings, identity_data, "purchases"
    )
    client.post(
        "/api/v1/sales",
        headers={**headers, "Idempotency-Key": "consume-purchase"},
        json={
            "branch_id": str(identity_data["branch_a"]),
            "client_id": customer["id"],
            "lines": [{"product_id": product["id"], "quantity": 9}],
        },
    ).raise_for_status()
    path = f"/api/v1/purchases/{doc['id']}"
    result = client.post(
        path + "/returns",
        headers={**headers, "Idempotency-Key": "not-enough-stock"},
        json={
            "reason": "Devolución no disponible",
            "lines": [{"line_id": doc["lines"][0]["id"], "quantity": 2}],
        },
    )
    assert result.status_code == 409
    assert client.get(path + "/returns", headers=headers).json() == []
    assert client.get(path, headers=headers).json()["net_total"] == "20.00"
    assert (
        client.get(f"/api/v1/products/{product['id']}/stock", headers=headers).json()[0]["quantity"]
        == 1
    )


@pytest.mark.parametrize("kind", ["purchases", "sales"])
def test_returns_reduce_payable_balance_and_reject_foreign_lines(
    client, settings, identity_data, kind
):
    headers, doc, _, _ = prepared_document(client, settings, identity_data, kind)
    path = f"/api/v1/{kind}/{doc['id']}"
    invalid = client.post(
        path + "/returns",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "reason": "Referencia incorrecta",
            "lines": [{"line_id": str(uuid4()), "quantity": 1}],
        },
    )
    assert invalid.status_code == 422
    client.post(
        path + "/returns",
        headers={**headers, "Idempotency-Key": "return-before-pay"},
        json={
            "reason": "Reducir saldo del documento",
            "lines": [{"line_id": doc["lines"][0]["id"], "quantity": 1}],
        },
    ).raise_for_status()
    detail = client.get(path, headers=headers).json()
    assert Decimal(detail["balance_due"]) == Decimal(doc["total"]) - (
        2 if kind == "purchases" else 5
    )
    assert (
        client.post(
            path + "/payments",
            headers={**headers, "Idempotency-Key": "too-much-payment"},
            json={"amount": doc["total"], "method": "cash"},
        ).status_code
        == 409
    )
    assert (
        client.post(
            path + "/payments",
            headers={**headers, "Idempotency-Key": "adjusted-payment"},
            json={"amount": detail["balance_due"], "method": "cash"},
        ).status_code
        == 201
    )
    assert client.get(path, headers=headers).json()["status"] == "paid"


@pytest.mark.integration
def test_concurrent_returns_cannot_exceed_original_quantity(
    client, settings, identity_data, db_factory
):
    with db_factory() as db:
        if db.get_bind().dialect.name != "postgresql":
            pytest.skip("Requiere PostgreSQL local")
    headers, doc, product, _ = prepared_document(client, settings, identity_data, "purchases")
    path = f"/api/v1/purchases/{doc['id']}/returns"

    def send(index):
        return client.post(
            path,
            headers={**headers, "Idempotency-Key": f"concurrent-return-{index}"},
            json={
                "reason": "Devolución simultánea",
                "lines": [{"line_id": doc["lines"][0]["id"], "quantity": 6}],
            },
        )

    with ThreadPoolExecutor(max_workers=2) as pool:
        results = list(pool.map(send, range(2)))
    assert sorted(item.status_code for item in results) == [201, 409]
    assert (
        client.get(f"/api/v1/products/{product['id']}/stock", headers=headers).json()[0]["quantity"]
        == 4
    )
