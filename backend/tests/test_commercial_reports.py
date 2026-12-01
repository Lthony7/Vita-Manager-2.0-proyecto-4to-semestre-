from datetime import UTC, datetime
from uuid import UUID

import pytest
from sqlalchemy import delete, select
from test_document_returns import prepared_document
from test_sales_cash_api import _headers

from app.db.models import MembershipRole, Product, Purchase, SaleInvoice, SaleLine


@pytest.mark.parametrize(
    "report",
    [
        "sales",
        "purchases",
        "inventory",
        "expenses",
        "margins",
        "receivables",
        "payables",
        "cash",
        "branches",
    ],
)
def test_reports_enforce_company_branch_and_date_scope(client, settings, identity_data, report):
    headers, _, _, _ = prepared_document(client, settings, identity_data, "sales")
    response = client.get(f"/api/v1/reports/{report}", headers=headers)
    assert response.status_code == 200, response.text
    assert response.json()["columns"]
    assert (
        client.get(
            f"/api/v1/reports/{report}?branch_id={identity_data['branch_b']}", headers=headers
        ).status_code
        == 403
    )
    other = _headers(identity_data["user_id"], identity_data["membership_b"], settings)
    rows = client.get(f"/api/v1/reports/{report}", headers=other).json()
    # Branch summary can contain its own branch with zero totals, never the first company's sales.
    assert rows["total"] == (1 if report == "branches" else 0)
    if report == "branches":
        assert rows["totals"]["sales"] == "0.00"
    assert (
        client.get(
            f"/api/v1/reports/{report}?date_from=2026-12-01&date_to=2026-11-01", headers=headers
        ).status_code
        == 422
    )


def test_margins_follow_returns_and_missing_cost_stays_unknown(
    client, settings, identity_data, db_factory
):
    headers, doc, _, _ = prepared_document(client, settings, identity_data, "sales")
    path = f"/api/v1/sales/{doc['id']}"
    client.post(
        path + "/returns",
        headers={**headers, "Idempotency-Key": "report-return-one"},
        json={
            "reason": "Devolución para verificación",
            "lines": [{"line_id": doc["lines"][0]["id"], "quantity": 1}],
        },
    ).raise_for_status()
    result = client.get("/api/v1/reports/margins", headers=headers)
    assert result.status_code == 200, result.text
    totals = result.json()["totals"]
    assert (
        totals["net_total"] == "20.00"
        and totals["cost"] == "8.00"
        and totals["gross_margin"] == "12.00"
    )
    dashboard = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert dashboard["receivables"] == "20.00" and dashboard["payables"] == "20.00"
    branch = client.get("/api/v1/reports/branches", headers=headers).json()
    assert branch["totals"]["operating_result"] == "12.00"
    with db_factory() as db:
        line = db.scalar(select(SaleLine).where(SaleLine.invoice_id == UUID(doc["id"])))
        line.unit_cost = None
        db.commit()
    missing = client.get("/api/v1/reports/margins", headers=headers).json()
    assert missing["items"][0]["gross_margin"] is None
    assert missing["totals"]["gross_margin"] is None
    assert missing["totals"]["unknown_cost_lines"] == "1"
    assert (
        client.get("/api/v1/reports/branches", headers=headers).json()["totals"]["operating_result"]
        is None
    )


def test_report_csv_neutralizes_formulas_and_uses_ecuador_dates(
    client, settings, identity_data, db_factory
):
    headers, doc, product, _ = prepared_document(client, settings, identity_data, "sales")
    with db_factory() as db:
        db.get(Product, UUID(product["id"])).name = "=SUM(1,2)"
        db.get(SaleInvoice, UUID(doc["id"])).created_at = datetime(2026, 11, 30, 2, tzinfo=UTC)
        db.commit()
    csv = client.get("/api/v1/reports/inventory?export=true", headers=headers)
    assert csv.status_code == 200, csv.text
    assert "text/csv" in csv.headers["content-type"]
    assert "'=SUM(1,2)" in csv.text
    assert (
        client.get(
            "/api/v1/reports/sales?date_from=2026-11-29&date_to=2026-11-29", headers=headers
        ).json()["total"]
        == 1
    )
    assert (
        client.get(
            "/api/v1/reports/sales?date_from=2026-11-30&date_to=2026-11-30", headers=headers
        ).json()["total"]
        == 0
    )


def test_dashboard_uses_ecuador_day_with_utc_storage(
    client, settings, identity_data, db_factory, monkeypatch
):
    import app.modules.reports.router as dashboard_router

    class FrozenDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            return datetime(2026, 11, 30, 17, tzinfo=UTC).astimezone(tz)

    monkeypatch.setattr(dashboard_router, "datetime", FrozenDatetime)
    headers, doc, _, _ = prepared_document(client, settings, identity_data, "sales")
    with db_factory() as db:
        db.get(SaleInvoice, UUID(doc["id"])).created_at = datetime(2026, 12, 1, 4, 59, tzinfo=UTC)
        db.commit()
    summary = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert summary["today_sales"] == "25.00"
    with db_factory() as db:
        db.get(SaleInvoice, UUID(doc["id"])).created_at = datetime(2026, 12, 1, 5, tzinfo=UTC)
        db.commit()
    summary = client.get("/api/v1/dashboard/summary", headers=headers).json()
    assert summary["today_sales"] == "0.00" and summary["month_sales"] == "0.00"


def test_history_filters_validate_timezone_and_purchase_dates(
    client, settings, identity_data, db_factory
):
    headers, doc, product, _ = prepared_document(client, settings, identity_data, "purchases")
    with db_factory() as db:
        db.get(Purchase, UUID(doc["id"])).created_at = datetime(2026, 12, 1, 4, 30, tzinfo=UTC)
        db.commit()
    for path in (
        "purchases",
        "sales",
        "expenses",
        "cash-sessions/history",
        f"products/{product['id']}/movements",
    ):
        response = client.get(
            f"/api/v1/{path}",
            headers=headers,
            params={"date_from": "2026-11-30T00:00:00", "date_to": "2026-12-01T00:00:00Z"},
        )
        assert response.status_code == 422, response.text
        assert response.json()["error"]["code"] == "timezone_required"
        assert (
            client.get(
                f"/api/v1/{path}",
                headers=headers,
                params={"date_from": "2026-12-01T00:00:00Z", "date_to": "2026-11-30T00:00:00Z"},
            ).status_code
            == 422
        )
    response = client.get(
        "/api/v1/purchases",
        headers=headers,
        params={"date_from": "2026-11-30T00:00:00-05:00", "date_to": "2026-11-30T23:59:59-05:00"},
    )
    assert response.status_code == 200 and len(response.json()) == 1
    response = client.get(
        "/api/v1/purchases", headers=headers, params={"date_from": "2026-12-01T00:00:00-05:00"}
    )
    assert response.status_code == 200 and response.json() == []


def test_reports_require_explicit_permission(client, settings, identity_data, db_factory):
    headers, _, _, _ = prepared_document(client, settings, identity_data, "sales")
    with db_factory() as db:
        db.execute(
            delete(MembershipRole).where(
                MembershipRole.membership_id == identity_data["membership_a"]
            )
        )
        db.commit()
    assert client.get("/api/v1/reports/sales", headers=headers).status_code == 403
    assert client.get("/api/v1/reports/sales?export=true", headers=headers).status_code == 403
