from decimal import Decimal
from typing import Literal
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.models import PurchasePayment, SalePayment
from app.db.models.returns import CommercialReturn, DocumentRefund

DocumentKind = Literal["sales", "purchases"]


def document_balance(
    db: Session, kind: DocumentKind, company_id: UUID, document_id: UUID, total: Decimal
) -> dict[str, Decimal]:
    payment = SalePayment if kind == "sales" else PurchasePayment
    payment_key = SalePayment.invoice_id if kind == "sales" else PurchasePayment.purchase_id
    return_key = CommercialReturn.sale_id if kind == "sales" else CommercialReturn.purchase_id
    refund_key = DocumentRefund.sale_id if kind == "sales" else DocumentRefund.purchase_id
    paid = db.scalar(
        select(func.coalesce(func.sum(payment.amount), 0)).where(
            payment.company_id == company_id, payment_key == document_id
        )
    ) or Decimal("0")
    returned = db.scalar(
        select(func.coalesce(func.sum(CommercialReturn.amount), 0)).where(
            CommercialReturn.company_id == company_id, return_key == document_id
        )
    ) or Decimal("0")
    refunded = db.scalar(
        select(func.coalesce(func.sum(DocumentRefund.amount), 0)).where(
            DocumentRefund.company_id == company_id, refund_key == document_id
        )
    ) or Decimal("0")
    net = total - returned
    values = {
        "amount_paid": paid,
        "returned_amount": returned,
        "refunded_amount": refunded,
        "net_total": net,
        "balance_due": max(net - paid + refunded, Decimal("0")),
        "credit_balance": max(paid - refunded - net, Decimal("0")),
    }

    return {key: value.quantize(Decimal("0.01")) for key, value in values.items()}
