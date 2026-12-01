import hashlib
import json
from decimal import Decimal
from uuid import UUID

from fastapi import HTTPException
from pydantic import BaseModel
from sqlalchemy import select, text
from sqlalchemy.orm import Session

from app.db.models import Branch, IdempotencyRequest
from app.modules.identity.context import TenantContext


def validate_total(total: Decimal) -> None:
    if total > Decimal("9999999999.99"):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "amount_out_of_range",
                "message": "El total excede el importe permitido.",
            },
        )


def conflict() -> HTTPException:
    return HTTPException(
        status_code=409,
        detail={
            "code": "idempotency_key_reused",
            "message": "Esta clave ya se utilizó. Revisa la operación antes de volver a enviarla.",
        },
    )


def reserve_request(
    db: Session,
    context: TenantContext,
    operation: str,
    key: str,
    payload: BaseModel,
    resource_id: UUID | None = None,
) -> tuple[IdempotencyRequest, bool]:
    # A PostgreSQL transaction lock covers reservation and all business writes.
    # Hash collisions only serialize unrelated requests; authorization never uses this hash.
    lock_name = f"{context.company_id}:{operation}:{key}"
    if db.get_bind().dialect.name == "postgresql":
        lock_id = int.from_bytes(hashlib.sha256(lock_name.encode()).digest()[:8], signed=True)
        db.execute(text("SELECT pg_advisory_xact_lock(:key)"), {"key": lock_id})
    canonical = json.dumps(
        {"payload": payload.model_dump(mode="json"), "resource": str(resource_id)},
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=True,
    )
    fingerprint = hashlib.sha256(canonical.encode()).hexdigest()
    record = db.get(IdempotencyRequest, (context.company_id, operation, key))
    if record is not None:
        if record.request_hash != fingerprint:
            raise conflict()
        return record, True
    record = IdempotencyRequest(
        company_id=context.company_id, operation=operation, key=key, request_hash=fingerprint
    )
    db.add(record)
    db.flush()
    return record, False


def validate_replay(
    db: Session,
    context: TenantContext,
    branch_id: UUID,
    verified: bool,
) -> None:
    active = db.scalar(
        select(Branch.id).where(
            Branch.id == branch_id,
            Branch.company_id == context.company_id,
            Branch.status == "active",
            Branch.id.in_(context.branch_ids),
        )
    )
    if active is None:
        raise HTTPException(
            status_code=403,
            detail={
                "code": "branch_access_denied",
                "message": "No tienes acceso a esa sucursal.",
            },
        )
    # Pre-migration operations have no trustworthy fingerprint: fail closed.
    if not verified:
        raise conflict()
