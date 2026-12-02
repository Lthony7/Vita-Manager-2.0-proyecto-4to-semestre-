from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.modules.identity.context import TenantContext, get_current_tenant_context
from app.modules.subscriptions.service import subscription_summary

router = APIRouter(tags=["Suscripción del comercio"])


@router.get("/subscription")
def current_subscription(
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> dict[str, object]:
    return subscription_summary(db, context.company_id)
