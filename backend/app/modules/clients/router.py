from typing import Literal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.audit import record_event
from app.db.models import Client
from app.db.session import get_db
from app.modules.clients.schemas import ClientCreate, ClientPage, ClientRead, ClientUpdate
from app.modules.identity.context import (
    TenantContext,
    get_current_tenant_context,
    require_permission,
)

router = APIRouter(prefix="/clients", tags=["Clientes"])


def find_client(db: Session, company_id: UUID, client_id: UUID) -> Client:
    client = db.scalar(
        select(Client).where(Client.id == client_id, Client.company_id == company_id)
    )
    if client is None:
        raise HTTPException(
            status_code=404,
            detail={"code": "client_not_found", "message": "No se encontró el cliente."},
        )
    return client


@router.get("", response_model=ClientPage)
def list_clients(
    search: str | None = Query(default=None, max_length=100),
    state: Literal["active", "inactive", "all"] = Query("active"),
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> ClientPage:
    require_permission("clients:manage")(context)
    conditions = [Client.company_id == context.company_id]
    if state != "all":
        conditions.append(Client.is_active.is_(state == "active"))
    term = search.strip() if search else ""
    if term:
        pattern = f"%{term}%"
        conditions.append(
            or_(
                Client.full_name.ilike(pattern),
                Client.document_number.ilike(pattern),
                Client.email.ilike(pattern),
            )
        )
    total = db.scalar(select(func.count()).select_from(Client).where(*conditions)) or 0
    items = db.scalars(
        select(Client)
        .where(*conditions)
        .order_by(Client.full_name, Client.id)
        .offset((page - 1) * page_size)
        .limit(page_size)
    ).all()
    return ClientPage(
        items=[ClientRead.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.post("", response_model=ClientRead, status_code=201)
def create_client(
    payload: ClientCreate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Client:
    require_permission("clients:manage")(context)
    client = Client(company_id=context.company_id, **payload.model_dump())
    db.add(client)
    try:
        db.flush()
        record_event(db, context, "clients", client.id, "created")
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "code": "duplicate_client_document",
                "message": "Ya existe un cliente con esa identificación.",
            },
        ) from exc
    db.refresh(client)
    return client


@router.get("/{client_id}", response_model=ClientRead)
def get_client(
    client_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Client:
    require_permission("clients:manage")(context)
    client = find_client(db, context.company_id, client_id)
    if not client.is_active:
        raise HTTPException(
            status_code=404,
            detail={"code": "client_not_found", "message": "No se encontró el cliente."},
        )
    return client


@router.put("/{client_id}", response_model=ClientRead)
def update_client(
    client_id: UUID,
    payload: ClientUpdate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Client:
    require_permission("clients:manage")(context)
    client = find_client(db, context.company_id, client_id)
    if not client.is_active:
        raise HTTPException(
            status_code=404,
            detail={"code": "client_not_found", "message": "No se encontró el cliente."},
        )
    changed = [
        field for field, value in payload.model_dump().items() if getattr(client, field) != value
    ]
    for field, value in payload.model_dump().items():
        setattr(client, field, value)
    try:
        if changed:
            record_event(db, context, "clients", client.id, "updated", {"fields": changed})
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "code": "duplicate_client_document",
                "message": "Ya existe un cliente con esa identificación.",
            },
        ) from exc
    db.refresh(client)
    return client


@router.delete("/{client_id}", status_code=204)
def deactivate_client(
    client_id: UUID,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> None:
    require_permission("clients:manage")(context)
    client = find_client(db, context.company_id, client_id)
    if not client.is_active:
        raise HTTPException(
            status_code=404,
            detail={"code": "client_not_found", "message": "No se encontró el cliente."},
        )
    client.is_active = False
    record_event(
        db, context, "clients", client.id, "state_changed", {"before": True, "after": False}
    )
    db.commit()
