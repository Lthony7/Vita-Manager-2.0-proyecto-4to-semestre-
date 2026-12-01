from uuid import UUID, uuid4

from test_sales_cash_api import _headers

from app.db.models import CashMovement, CashSession, Expense


def test_expense_void_preserves_closed_session_and_is_idempotent(
    client, settings, identity_data, db_factory
):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    branch = str(identity_data["branch_a"])
    original = client.post(
        "/api/v1/cash-sessions",
        headers=headers,
        json={"branch_id": branch, "opening_cash": "50.00"},
    ).json()
    expense = client.post(
        "/api/v1/expenses",
        headers={**headers, "Idempotency-Key": str(uuid4())},
        json={
            "branch_id": branch,
            "category": "Transporte",
            "description": "Pago registrado por error",
            "amount": "10.00",
            "payment_method": "cash",
        },
    ).json()
    closed = client.post(
        f"/api/v1/cash-sessions/{original['id']}/close",
        headers=headers,
        json={"counted_cash": "40.00"},
    )
    assert closed.status_code == 200, closed.text
    path = f"/api/v1/expenses/{expense['id']}/void"
    key = {**headers, "Idempotency-Key": "expense-void-case"}
    payload = {"reason": "Pago duplicado recuperado"}
    assert client.post(path, headers=key, json=payload).status_code == 409
    current = client.post(
        "/api/v1/cash-sessions",
        headers=headers,
        json={"branch_id": branch, "opening_cash": "40.00"},
    ).json()
    assert (
        client.post(
            path, headers={**other, "Idempotency-Key": "other-void-case"}, json=payload
        ).status_code
        == 404
    )
    result = client.post(path, headers=key, json=payload)
    assert result.status_code == 201, result.text
    assert result.json()["session_id"] == current["id"]
    assert result.json()["movement_type"] == "income"
    assert client.post(path, headers=key, json=payload).json()["id"] == result.json()["id"]
    assert (
        client.post(
            path, headers={**headers, "Idempotency-Key": "second-void-key"}, json=payload
        ).status_code
        == 409
    )
    assert (
        client.get(f"/api/v1/cash-sessions/current?branch_id={branch}", headers=headers).json()[
            "expected_cash"
        ]
        == "50.00"
    )
    with db_factory() as db:
        assert db.get(CashSession, UUID(original["id"])).expected_cash == 40
        assert db.get(Expense, UUID(expense["id"])).status == "void"
        reversal = db.get(CashMovement, UUID(result.json()["id"]))
        assert reversal.reversal_of_id == db.get(Expense, UUID(expense["id"])).cash_movement_id


def test_cash_correction_rejects_overdraw_and_requires_closing_explanation(
    client, settings, identity_data
):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    branch = str(identity_data["branch_a"])
    session = client.post(
        "/api/v1/cash-sessions", headers=headers, json={"branch_id": branch, "opening_cash": "5.00"}
    ).json()
    path = f"/api/v1/cash-sessions/{session['id']}"
    rejected = client.post(
        path + "/movements",
        headers={**headers, "Idempotency-Key": "overdraw-manual"},
        json={"movement_type": "expense", "amount": "6.00", "description": "Retiro no disponible"},
    )
    assert rejected.status_code == 409
    assert client.get(path + "/movements", headers=headers).json() == []
    assert (
        client.post(path + "/close", headers=headers, json={"counted_cash": "4.00"}).status_code
        == 422
    )
    close = client.post(
        path + "/close",
        headers=headers,
        json={"counted_cash": "4.00", "closing_note": "Faltante documentado en arqueo"},
    )
    assert close.status_code == 200 and close.json()["difference"] == "-1.00"
    history = client.get(f"/api/v1/cash-sessions/history?branch_id={branch}", headers=headers)
    assert history.status_code == 200, history.text
    assert history.json()[0]["closing_note"] == "Faltante documentado en arqueo"
    assert (
        client.get(
            f"/api/v1/cash-sessions/history?branch_id={identity_data['branch_b']}", headers=headers
        ).status_code
        == 403
    )


def test_manual_reversal_does_not_delete_original(client, settings, identity_data):
    headers = _headers(identity_data["user_id"], identity_data["membership_a"], settings)
    branch = str(identity_data["branch_a"])
    session = client.post(
        "/api/v1/cash-sessions", headers=headers, json={"branch_id": branch, "opening_cash": "5.00"}
    ).json()
    path = f"/api/v1/cash-sessions/{session['id']}"
    movement = client.post(
        path + "/movements",
        headers={**headers, "Idempotency-Key": "manual-original"},
        json={"movement_type": "income", "amount": "10.00", "description": "Aporte duplicado"},
    ).json()
    endpoint = f"/api/v1/cash-movements/{movement['id']}/reverse"
    key = {**headers, "Idempotency-Key": "manual-compensation"}
    reversal = client.post(endpoint, headers=key, json={"reason": "Corregir aporte duplicado"})
    assert reversal.status_code == 201, reversal.text
    assert reversal.json()["reversal_of_id"] == movement["id"]
    assert (
        client.post(endpoint, headers=key, json={"reason": "Corregir aporte duplicado"}).json()[
            "id"
        ]
        == reversal.json()["id"]
    )
    assert len(client.get(path + "/movements", headers=headers).json()) == 2
    assert (
        client.get(f"/api/v1/cash-sessions/current?branch_id={branch}", headers=headers).json()[
            "expected_cash"
        ]
        == "5.00"
    )
