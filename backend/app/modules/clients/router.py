from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy import func, or_, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.db.models import Client
from app.db.session import get_db
from app.modules.clients.schemas import ClientCreate, ClientPage, ClientRead, ClientUpdate
from app.modules.identity.context import TenantContext, get_current_tenant_context

router = APIRouter(prefix="/clients", tags=["Clientes"])


def require_owner(context: TenantContext) -> None:
    if not context.role_codes.intersection({"owner", "administrador"}):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "permission_denied",
                "message": "No tienes permiso para gestionar clientes.",
            },
        )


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
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> ClientPage:
    require_owner(context)
    conditions = [Client.company_id == context.company_id, Client.is_active.is_(True)]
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
    return ClientPage(items=list(items), total=total, page=page, page_size=page_size)


@router.post("", response_model=ClientRead, status_code=201)
def create_client(
    payload: ClientCreate,
    context: TenantContext = Depends(get_current_tenant_context),
    db: Session = Depends(get_db),
) -> Client:
    require_owner(context)
    client = Client(company_id=context.company_id, **payload.model_dump())
    db.add(client)
    try:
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
    require_owner(context)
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
    require_owner(context)
    client = find_client(db, context.company_id, client_id)
    if not client.is_active:
        raise HTTPException(
            status_code=404,
            detail={"code": "client_not_found", "message": "No se encontró el cliente."},
        )
    for field, value in payload.model_dump().items():
        setattr(client, field, value)
    try:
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
    require_owner(context)
    client = find_client(db, context.company_id, client_id)
    if not client.is_active:
        raise HTTPException(
            status_code=404,
            detail={"code": "client_not_found", "message": "No se encontró el cliente."},
        )
    client.is_active = False
    db.commit()
