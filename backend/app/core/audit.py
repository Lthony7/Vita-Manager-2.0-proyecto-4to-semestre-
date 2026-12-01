from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.db.models.audit import AuditEvent
from app.modules.identity.context import TenantContext


def record_event(
    db: Session,
    context: TenantContext,
    entity_type: str,
    entity_id: UUID,
    action: str,
    details: dict[str, Any] | None = None,
    branch_id: UUID | None = None,
) -> None:
    """Append in the caller's transaction. Pass only explicit commercial fields, never secrets."""
    db.add(
        AuditEvent(
            company_id=context.company_id,
            branch_id=branch_id,
            user_id=context.user_id,
            entity_type=entity_type,
            entity_id=entity_id,
            action=action,
            details=details or {},
        )
    )
