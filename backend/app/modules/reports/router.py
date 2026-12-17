from datetime import UTC, datetime, time, timedelta
from decimal import Decimal
from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Branch,
    Client,
    CommercialReturn,
    InventoryMovement,
    InventoryPosition,
    Product,
    Purchase,
    SaleInvoice,
)
from app.db.session import get_db
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)
from app.modules.reports.commercial import BUSINESS_TIMEZONE, balance_expressions
from app.modules.reports.dashboard import DashboardOverview, build_overview

router = APIRouter(prefix="/dashboard", tags=["Dashboard y reportes"])


@router.get("/overview")
def dashboard_overview(
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
):
    require_permission("reports:read")(context)
    overview = build_overview(db, context, None, 7, datetime.now(BUSINESS_TIMEZONE))
    return {
        "period_days": overview.period_days,
        "branch_id": str(overview.branch_id) if overview.branch_id else None,
        "branches": [{"id": str(b.id), "name": b.name} for b in overview.branches],
        "sales_total": str(overview.sales_total),
        "gross_margin_total": str(overview.gross_margin_total) if overview.gross_margin_total else None,
        "series": [
            {
                "date": str(p.date),
                "sales": str(p.sales),
                "gross_margin": str(p.gross_margin) if p.gross_margin else None,
            }
            for p in overview.series
        ],
        "stock_counts": {
            "available": overview.stock_counts.available,
            "low": overview.stock_counts.low,
            "out": overview.stock_counts.out,
        },
        "stock_alerts": [
            {
                "product_id": str(a.product_id),
                "product_name": a.product_name,
                "sku": a.sku,
                "unit": a.unit,
                "branch_id": str(a.branch_id),
                "branch_name": a.branch_name,
                "quantity": str(a.quantity),
                "minimum": str(a.minimum),
                "status": a.status,
                "supplier_id": str(a.supplier_id) if a.supplier_id else None,
                "supplier_name": a.supplier_name,
            }
            for a in overview.stock_alerts
        ],
    }


def as_money(value: Decimal | int | float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


@router.get("/summary")
def dashboard_summary(
    branch_id: str | None = Query(default=None),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, Decimal | int]:
    require_permission("reports:read")(context)
    branch_uuid: UUID | None = None
    if branch_id and branch_id.strip():
        try:
            branch_uuid = UUID(branch_id.strip())
        except (ValueError, TypeError):
            branch_uuid = None
    if branch_uuid is not None and branch_uuid not in context.branch_ids:
        raise HTTPException(
            403,
            detail={"code": "branch_access_denied", "message": "No tienes acceso a esa sucursal."},
        )
    branch_ids = [branch_uuid] if branch_uuid else list(context.branch_ids)
    now = datetime.now(BUSINESS_TIMEZONE)
    today_start = datetime.combine(now.date(), time.min, tzinfo=BUSINESS_TIMEZONE).astimezone(UTC)
    next_day = today_start + timedelta(days=1)
    month_start = today_start.replace(day=1)

    today_sales = db.scalar(
        select(func.coalesce(func.sum(SaleInvoice.total), 0)).where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(branch_ids),
            SaleInvoice.created_at >= today_start,
            SaleInvoice.created_at < next_day,
        )
    ) or Decimal("0")
    month_sales = db.scalar(
        select(func.coalesce(func.sum(SaleInvoice.total), 0)).where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(branch_ids),
            SaleInvoice.created_at >= month_start,
            SaleInvoice.created_at < next_day,
        )
    ) or Decimal("0")

    def returns_in_period(start: datetime) -> Decimal:
        return db.scalar(
            select(func.coalesce(func.sum(CommercialReturn.amount), 0)).where(
                CommercialReturn.company_id == context.company_id,
                CommercialReturn.branch_id.in_(branch_ids),
                CommercialReturn.sale_id.is_not(None),
                CommercialReturn.created_at >= start,
                CommercialReturn.created_at < next_day,
            )
        ) or Decimal("0")

    today_sales -= returns_in_period(today_start)
    month_sales -= returns_in_period(month_start)
    sale_balances = balance_expressions("sales", context.company_id)
    purchase_balances = balance_expressions("purchases", context.company_id)
    receivables = db.scalar(
        select(func.coalesce(func.sum(sale_balances["balance"]), 0))
        .select_from(SaleInvoice)
        .where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(branch_ids),
        )
    ) or Decimal("0")
    payables = db.scalar(
        select(func.coalesce(func.sum(purchase_balances["balance"]), 0))
        .select_from(Purchase)
        .where(Purchase.company_id == context.company_id, Purchase.branch_id.in_(branch_ids))
    ) or Decimal("0")

    branch_stock = (
        select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0))
        .where(
            InventoryMovement.product_id == Product.id,
            InventoryMovement.company_id == context.company_id,
            InventoryMovement.branch_id == Branch.id,
        )
        .correlate(Product, Branch)
        .scalar_subquery()
    )
    minimum = func.coalesce(InventoryPosition.minimum_stock, Product.minimum_stock)
    active_products = (
        db.scalar(
            select(func.count())
            .select_from(Product)
            .where(
                Product.company_id == context.company_id,
                Product.is_active.is_(True),
            )
        )
        or 0
    )
    low_stock = (
        db.scalar(
            select(func.count(func.distinct(Product.id)))
            .select_from(Product)
            .join(Branch, Branch.company_id == Product.company_id)
            .outerjoin(
                InventoryPosition,
                (InventoryPosition.company_id == Product.company_id)
                & (InventoryPosition.product_id == Product.id)
                & (InventoryPosition.branch_id == Branch.id),
            )
            .where(
                Product.company_id == context.company_id,
                Product.is_active.is_(True),
                Branch.id.in_(branch_ids),
                minimum > 0,
                branch_stock <= minimum,
            )
        )
        or 0
    )
    clients = (
        db.scalar(
            select(func.count())
            .select_from(Client)
            .where(
                Client.company_id == context.company_id,
                Client.is_active.is_(True),
            )
        )
        or 0
    )
    return {
        "today_sales": as_money(today_sales),
        "month_sales": as_money(month_sales),
        "receivables": as_money(receivables),
        "payables": as_money(payables),
        "active_products": active_products,
        "low_stock_products": low_stock,
        "active_clients": clients,
    }
