from datetime import UTC, datetime, time, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import (
    Client,
    InventoryMovement,
    Product,
    Purchase,
    PurchasePayment,
    SaleInvoice,
    SalePayment,
)
from app.db.session import get_db
from app.modules.identity.context import TenantContext, get_current_tenant_context
from app.modules.transactions.router import require_owner

router = APIRouter(prefix="/dashboard", tags=["Dashboard y reportes"])


def as_money(value: Decimal | int | float) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.01"))


@router.get("/summary")
def dashboard_summary(
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, Decimal | int]:
    require_owner(context)
    now = datetime.now(UTC)
    today_start = datetime.combine(now.date(), time.min, tzinfo=UTC)
    next_day = today_start + timedelta(days=1)
    month_start = today_start.replace(day=1)

    today_sales = db.scalar(
        select(func.coalesce(func.sum(SaleInvoice.total), 0)).where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(context.branch_ids),
            SaleInvoice.status != "void",
            SaleInvoice.created_at >= today_start,
            SaleInvoice.created_at < next_day,
        )
    ) or Decimal("0")
    month_sales = db.scalar(
        select(func.coalesce(func.sum(SaleInvoice.total), 0)).where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(context.branch_ids),
            SaleInvoice.status != "void",
            SaleInvoice.created_at >= month_start,
            SaleInvoice.created_at < next_day,
        )
    ) or Decimal("0")

    sale_paid = (
        select(func.coalesce(func.sum(SalePayment.amount), 0))
        .where(
            SalePayment.invoice_id == SaleInvoice.id,
            SalePayment.company_id == context.company_id,
        )
        .correlate(SaleInvoice)
        .scalar_subquery()
    )
    receivables = db.scalar(
        select(func.coalesce(func.sum(SaleInvoice.total - sale_paid), 0)).where(
            SaleInvoice.company_id == context.company_id,
            SaleInvoice.branch_id.in_(context.branch_ids),
            SaleInvoice.status == "pending",
        )
    ) or Decimal("0")
    purchase_paid = (
        select(func.coalesce(func.sum(PurchasePayment.amount), 0))
        .where(
            PurchasePayment.purchase_id == Purchase.id,
            PurchasePayment.company_id == context.company_id,
        )
        .correlate(Purchase)
        .scalar_subquery()
    )
    payables = db.scalar(
        select(func.coalesce(func.sum(Purchase.total - purchase_paid), 0)).where(
            Purchase.company_id == context.company_id,
            Purchase.branch_id.in_(context.branch_ids),
            Purchase.status == "pending",
        )
    ) or Decimal("0")

    branch_stock = (
        select(func.coalesce(func.sum(InventoryMovement.quantity_delta), 0))
        .where(
            InventoryMovement.product_id == Product.id,
            InventoryMovement.company_id == context.company_id,
            InventoryMovement.branch_id.in_(context.branch_ids),
        )
        .correlate(Product)
        .scalar_subquery()
    )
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
            select(func.count())
            .select_from(Product)
            .where(
                Product.company_id == context.company_id,
                Product.is_active.is_(True),
                Product.minimum_stock > 0,
                Product.minimum_stock > branch_stock,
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
