"""Administración explícita de tenants. Nunca usa una sesión comercial como global."""

from typing import Any, Literal, NoReturn
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from pydantic import EmailStr, Field, field_validator
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core.schemas import InputModel
from app.core.security import hash_password
from app.db.models import (
    Branch,
    Company,
    Membership,
    MembershipBranch,
    MembershipRole,
    Permission,
    PlatformAuditEvent,
    Role,
    RolePermission,
    User,
)
from app.db.session import get_db
from app.modules.identity.schemas import InitialOwner
from app.modules.platform.context import (
    PlatformContext,
    ensure_administrator,
    get_platform_context,
    validate_access,
)
from app.modules.platform.service import lock_platform_changes
from app.modules.subscriptions.service import enforce_limit

router = APIRouter(prefix="/platform/companies", tags=["Empresas de plataforma"])

DEFAULT_BUSINESS_ROLES = {
    "manager": (
        "Administrador",
        "Gestión completa del negocio, incluidos usuarios y roles.",
        frozenset(
            {
                "company:read",
                "clients:manage",
                "catalog:manage",
                "inventory:manage",
                "sales:manage",
                "cash:manage",
                "purchases:manage",
                "expenses:manage",
                "reports:read",
                "users:manage",
                "roles:manage",
            }
        ),
    ),
    "seller": (
        "Vendedor",
        "Ventas y clientes; consulta de productos y existencias sin ajustes de inventario.",
        frozenset({"clients:read", "catalog:read", "inventory:read", "sales:manage"}),
    ),
    "warehouse": (
        "Bodega",
        "Consulta de catálogo y movimientos de inventario.",
        frozenset({"catalog:read", "inventory:manage"}),
    ),
}


def create_business_roles(db: Session, company_id: UUID) -> Role:
    """Add missing role templates without changing existing custom assignments."""
    permissions = {item.code: item for item in db.scalars(select(Permission))}
    required = set().union(*(template[2] for template in DEFAULT_BUSINESS_ROLES.values()))
    if not required.issubset(permissions):
        raise RuntimeError("El catálogo de permisos requiere aplicar las migraciones pendientes")
    roles = {
        role.code: role for role in db.scalars(select(Role).where(Role.company_id == company_id))
    }
    new_codes: set[str] = set()
    if "owner" not in roles:
        roles["owner"] = Role(company_id=company_id, code="owner", name="Propietario")
        new_codes.add("owner")
    for code, (name, description, _) in DEFAULT_BUSINESS_ROLES.items():
        if code not in roles:
            roles[code] = Role(company_id=company_id, code=code, name=name, description=description)
            new_codes.add(code)
    db.add_all(roles[code] for code in new_codes)
    db.flush()
    role_ids = [role.id for role in roles.values()]
    existing_links = {
        (role_id, permission_id)
        for role_id, permission_id in db.execute(
            select(RolePermission.role_id, RolePermission.permission_id).where(
                RolePermission.role_id.in_(role_ids)
            )
        )
    }
    for code, role in roles.items():
        if code not in new_codes and code != "owner":
            continue
        codes = permissions.keys() if code == "owner" else DEFAULT_BUSINESS_ROLES[code][2]
        db.add_all(
            RolePermission(role_id=role.id, permission_id=permissions[permission_code].id)
            for permission_code in codes
            if (role.id, permissions[permission_code].id) not in existing_links
        )
    return roles["owner"]


class Reason(InputModel):
    reason: str = Field(min_length=5, max_length=240)

    @field_validator("reason")
    @classmethod
    def clean_reason(cls, value: str) -> str:
        if len(value.strip()) < 5:
            raise ValueError("Explica el motivo del cambio")
        return value.strip()


class CompanyInput(Reason):
    legal_name: str = Field(min_length=2, max_length=180)
    trade_name: str | None = Field(default=None, max_length=180)
    tax_id: str | None = Field(default=None, pattern=r"^\d{13}$")
    status: Literal["active", "suspended"] = "active"

    @field_validator("legal_name", "trade_name")
    @classmethod
    def clean_name(cls, value: str | None) -> str | None:
        if value is not None and len(value.strip()) < 2:
            raise ValueError("Escribe al menos dos caracteres")
        return value.strip() if value else None


class CompanyCreate(CompanyInput):
    owner_email: EmailStr
    owner_name: str | None = Field(default=None, min_length=2, max_length=180)
    owner_password: str | None = Field(default=None, min_length=12, max_length=256)
    branch_name: str = Field(min_length=2, max_length=160)
    branch_code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")


class BranchInput(Reason):
    name: str = Field(min_length=2, max_length=160)
    code: str = Field(min_length=1, max_length=40, pattern=r"^[A-Za-z0-9_-]+$")
    status: Literal["active", "inactive"] = "active"

    @field_validator("name")
    @classmethod
    def clean_name(cls, value: str) -> str:
        if len(value.strip()) < 2:
            raise ValueError("Escribe el nombre de la sucursal")
        return value.strip()

    @field_validator("code")
    @classmethod
    def clean_code(cls, value: str) -> str:
        return value.upper()


class MemberInput(Reason):
    email: EmailStr
    role_ids: list[UUID] = Field(min_length=1, max_length=10)
    branch_ids: list[UUID] = Field(min_length=1, max_length=50)
    status: Literal["active", "suspended"] = "active"


def fail(code: str, message: str, status: int = 409) -> NoReturn:
    raise HTTPException(status, detail={"code": code, "message": message})


def authorize_change(db: Session, actor: PlatformContext) -> PlatformContext:
    lock_platform_changes(db)
    actor = validate_access(db, actor.user_id, actor.version)
    ensure_administrator(actor)
    return actor


def company_or_404(db: Session, company_id: UUID) -> Company:
    company = db.get(Company, company_id)
    if company is None:
        raise HTTPException(
            404, detail={"code": "company_not_found", "message": "Empresa no encontrada."}
        )
    return company


def audit_change(
    db: Session,
    actor: PlatformContext,
    kind: str,
    target: UUID,
    action: str,
    reason: str,
    details: dict[str, Any],
) -> None:
    db.add(
        PlatformAuditEvent(
            actor_user_id=actor.user_id,
            source="api",
            entity_type=kind,
            entity_id=target,
            action=action,
            reason=reason,
            details=details,
        )
    )


def company_data(company: Company) -> dict[str, Any]:
    return {
        key: getattr(company, key) for key in ("id", "legal_name", "trade_name", "tax_id", "status")
    }


@router.post("", status_code=201)
def create_company(
    payload: CompanyCreate,
    actor: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    actor = authorize_change(db, actor)
    email = str(payload.owner_email).lower()
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        if not payload.owner_name or not payload.owner_password:
            fail(
                "owner_details_required",
                "La cuenta nueva necesita nombre y contraseña de al menos 12 caracteres.",
                422,
            )
        owner = InitialOwner(
            email=email, full_name=payload.owner_name, password=payload.owner_password
        )
        user = User(
            email=email, full_name=owner.full_name, password_hash=hash_password(owner.password)
        )
        db.add(user)
        db.flush()
    elif payload.owner_password or payload.owner_name:
        fail(
            "identity_exists",
            "La cuenta ya existe. Omite nombre y contraseña para conservar su identidad.",
        )
    if not user.is_active:
        fail("inactive_owner", "La identidad propietaria está desactivada.")
    if payload.tax_id and db.scalar(select(Company.id).where(Company.tax_id == payload.tax_id)):
        fail("duplicate_tax_id", "Ya existe una empresa con ese RUC.")
    company = Company(
        **payload.model_dump(include={"legal_name", "trade_name", "tax_id", "status"})
    )
    db.add(company)
    db.flush()
    branch = Branch(
        company_id=company.id, name=payload.branch_name.strip(), code=payload.branch_code.upper()
    )
    member = Membership(company_id=company.id, user_id=user.id)
    db.add_all([branch, member])
    db.flush()
    role = create_business_roles(db, company.id)
    db.add_all(
        [
            MembershipBranch(company_id=company.id, membership_id=member.id, branch_id=branch.id),
            MembershipRole(company_id=company.id, membership_id=member.id, role_id=role.id),
        ]
    )
    audit_change(
        db,
        actor,
        "company",
        company.id,
        "company_created",
        payload.reason,
        {"legal_name": company.legal_name, "owner_id": str(user.id)},
    )
    db.commit()
    return company_data(company)


@router.get("/{company_id}")
def detail(
    company_id: UUID,
    actor: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    company = company_or_404(db, company_id)
    branches = list(
        db.scalars(select(Branch).where(Branch.company_id == company_id).order_by(Branch.name))
    )
    roles = list(db.scalars(select(Role).where(Role.company_id == company_id).order_by(Role.name)))
    members = list(
        db.scalars(
            select(Membership)
            .where(Membership.company_id == company_id)
            .order_by(Membership.created_at)
        )
    )
    return {
        **company_data(company),
        "branches": [
            {"id": b.id, "name": b.name, "code": b.code, "status": b.status} for b in branches
        ],
        "roles": [{"id": r.id, "name": r.name, "code": r.code} for r in roles],
        "memberships": [
            {
                "id": m.id,
                "email": m.user.email,
                "full_name": m.user.full_name,
                "status": m.status,
                "role_ids": [r.role_id for r in m.role_links],
                "branch_ids": [b.branch_id for b in m.branch_links],
            }
            for m in members
        ],
    }


@router.put("/{company_id}")
def update_company(
    company_id: UUID,
    payload: CompanyInput,
    actor: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    actor = authorize_change(db, actor)
    company = company_or_404(db, company_id)
    if payload.tax_id and db.scalar(
        select(Company.id).where(Company.tax_id == payload.tax_id, Company.id != company_id)
    ):
        fail("duplicate_tax_id", "Ya existe una empresa con ese RUC.")
    before = {k: v for k, v in company_data(company).items() if k != "id"}
    for key, value in payload.model_dump(exclude={"reason"}).items():
        setattr(company, key, value)
    audit_change(
        db,
        actor,
        "company",
        company_id,
        "company_updated",
        payload.reason,
        {"before": before, "after": payload.model_dump(exclude={"reason"})},
    )
    db.commit()
    return company_data(company)


def save_branch(
    db: Session,
    actor: PlatformContext,
    company_id: UUID,
    payload: BranchInput,
    branch_id: UUID | None = None,
) -> dict[str, Any]:
    company_or_404(db, company_id)
    branch = db.get(Branch, branch_id) if branch_id else None
    if branch_id and (branch is None or branch.company_id != company_id):
        fail("branch_not_found", "Sucursal no encontrada en esta empresa.", 404)
    duplicate = select(Branch.id).where(
        Branch.company_id == company_id, func.upper(Branch.code) == payload.code
    )
    if branch_id:
        duplicate = duplicate.where(Branch.id != branch_id)
    if db.scalar(duplicate):
        fail("duplicate_branch", "El código de sucursal ya existe en la empresa.")
    if branch and branch.status == "active" and payload.status == "inactive":
        from app.db.models.transactions import CashSession

        if db.scalar(
            select(CashSession.id).where(
                CashSession.branch_id == branch.id, CashSession.status == "open"
            )
        ):
            fail("open_cash_session", "Cierra la caja antes de desactivar la sucursal.")
        if (
            db.scalar(
                select(func.count())
                .select_from(Branch)
                .where(Branch.company_id == company_id, Branch.status == "active")
            )
            or 0
        ) <= 1:
            fail("last_active_branch", "Debe permanecer al menos una sucursal activa.")
    if branch is None:
        if payload.status == "active":
            enforce_limit(db, company_id, "branches")
        branch = Branch(company_id=company_id)
        db.add(branch)
    elif payload.status == "active" and branch.status != "active":
        enforce_limit(db, company_id, "branches")
    for key, value in payload.model_dump(exclude={"reason"}).items():
        setattr(branch, key, value)
    db.flush()
    audit_change(
        db,
        actor,
        "branch",
        branch.id,
        "branch_saved",
        payload.reason,
        {"company_id": str(company_id), **payload.model_dump(exclude={"reason"})},
    )
    db.commit()
    return {"id": branch.id}


@router.post("/{company_id}/branches", status_code=201)
def create_branch(
    company_id: UUID,
    payload: BranchInput,
    actor: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return save_branch(db, authorize_change(db, actor), company_id, payload)


@router.put("/{company_id}/branches/{branch_id}")
def update_branch(
    company_id: UUID,
    branch_id: UUID,
    payload: BranchInput,
    actor: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    return save_branch(db, authorize_change(db, actor), company_id, payload, branch_id)


@router.put("/{company_id}/memberships")
def save_member(
    company_id: UUID,
    payload: MemberInput,
    actor: PlatformContext = Depends(get_platform_context),
    db: Session = Depends(get_db),
) -> dict[str, Any]:
    actor = authorize_change(db, actor)
    company_or_404(db, company_id)
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if user is None or not user.is_active:
        fail("user_unavailable", "Se necesita una identidad existente y activa.", 422)
    roles = list(
        db.scalars(
            select(Role).where(Role.company_id == company_id, Role.id.in_(set(payload.role_ids)))
        )
    )
    branches = list(
        db.scalars(
            select(Branch).where(
                Branch.company_id == company_id,
                Branch.id.in_(set(payload.branch_ids)),
                Branch.status == "active",
            )
        )
    )
    if len(roles) != len(set(payload.role_ids)) or len(branches) != len(set(payload.branch_ids)):
        fail(
            "invalid_company_assignment",
            "Los roles y sucursales activas deben pertenecer a esta empresa.",
            422,
        )
    member = db.scalar(
        select(Membership).where(Membership.company_id == company_id, Membership.user_id == user.id)
    )
    was_owner = (
        member
        and member.status == "active"
        and any(r.role.code == "owner" for r in member.role_links)
    )
    remains_owner = payload.status == "active" and any(r.code == "owner" for r in roles)
    if was_owner and not remains_owner:
        owners = (
            db.scalar(
                select(func.count())
                .select_from(Membership)
                .join(MembershipRole)
                .join(Role)
                .join(User, User.id == Membership.user_id)
                .where(
                    Membership.company_id == company_id,
                    Membership.status == "active",
                    Role.code == "owner",
                    User.is_active.is_(True),
                )
            )
            or 0
        )
        if owners <= 1:
            fail("last_company_owner", "Debe permanecer al menos un propietario activo.")
    if member is None:
        if payload.status == "active":
            enforce_limit(db, company_id, "users")
        member = Membership(company_id=company_id, user_id=user.id)
        db.add(member)
        db.flush()
    elif payload.status == "active" and member.status != "active":
        enforce_limit(db, company_id, "users")
    member.status = payload.status
    db.execute(delete(MembershipRole).where(MembershipRole.membership_id == member.id))
    db.execute(delete(MembershipBranch).where(MembershipBranch.membership_id == member.id))
    db.add_all(
        [
            MembershipRole(company_id=company_id, membership_id=member.id, role_id=r.id)
            for r in roles
        ]
    )
    db.add_all(
        [
            MembershipBranch(company_id=company_id, membership_id=member.id, branch_id=b.id)
            for b in branches
        ]
    )
    audit_change(
        db,
        actor,
        "membership",
        member.id,
        "membership_saved",
        payload.reason,
        {
            "company_id": str(company_id),
            "status": payload.status,
            "role_ids": [str(r.id) for r in roles],
            "branch_ids": [str(b.id) for b in branches],
        },
    )
    db.commit()
    return {"id": member.id}
