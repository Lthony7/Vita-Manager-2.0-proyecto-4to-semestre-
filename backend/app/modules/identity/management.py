from collections.abc import Sequence
from uuid import UUID, uuid4

from fastapi import HTTPException
from sqlalchemy import delete, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, selectinload

from app.core.security import hash_password
from app.db.models import (
    Branch,
    Membership,
    MembershipBranch,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    User,
)
from app.modules.identity.context import TenantContext
from app.modules.identity.schemas import MembershipCreate, MembershipUpdate, RoleCreate, RoleUpdate
from app.modules.subscriptions.service import enforce_limit

PROTECTED_ROLE_CODES = frozenset({"owner", "manager", "administrador"})
NON_ASSIGNABLE_ROLE_CODES = frozenset({"owner", "administrador"})
RESERVED_ROLE_PERMISSIONS = frozenset({"users:manage", "roles:manage"})


def _forbidden(code: str, message: str) -> HTTPException:
    return HTTPException(status_code=403, detail={"code": code, "message": message})


def _not_found(code: str, message: str) -> HTTPException:
    return HTTPException(status_code=404, detail={"code": code, "message": message})


def _ensure_owner(context: TenantContext) -> None:
    if not context.role_codes.intersection({"owner", "manager", "administrador"}):
        raise _forbidden(
            "owner_required",
            "Solo un propietario o administrador puede gestionar usuarios y roles.",
        )


def _branch_ids(db: Session, context: TenantContext, requested: Sequence[UUID]) -> list[UUID]:
    normalized = list(dict.fromkeys(requested))
    if not normalized or not set(normalized).issubset(context.branch_ids):
        raise _forbidden(
            "branch_access_denied", "Asigna una o más sucursales a las que tienes acceso."
        )
    found = set(
        db.scalars(
            select(Branch.id).where(
                Branch.id.in_(normalized),
                Branch.company_id == context.company_id,
                Branch.status == "active",
            )
        )
    )
    if found != set(normalized):
        raise _forbidden("branch_access_denied", "Una sucursal no pertenece al comercio activo.")
    return normalized


def _role_ids(db: Session, context: TenantContext, requested: Sequence[UUID]) -> list[Role]:
    normalized = list(dict.fromkeys(requested))
    if not normalized:
        raise HTTPException(
            status_code=422, detail={"code": "role_required", "message": "Asigna al menos un rol."}
        )
    roles = list(
        db.scalars(
            select(Role).where(Role.id.in_(normalized), Role.company_id == context.company_id)
        )
    )
    if len(roles) != len(normalized) or any(
        role.code in NON_ASSIGNABLE_ROLE_CODES for role in roles
    ):
        raise _forbidden(
            "role_assignment_denied", "El rol no existe o está reservado para propietarios."
        )
    return roles


def list_memberships(db: Session, context: TenantContext) -> list[Membership]:
    _ensure_owner(context)
    return list(
        db.scalars(
            select(Membership)
            .where(Membership.company_id == context.company_id)
            .where(
                ~Membership.branch_links.any(MembershipBranch.branch_id.not_in(context.branch_ids))
            )
            .options(
                selectinload(Membership.user),
                selectinload(Membership.role_links).joinedload(MembershipRole.role),
                selectinload(Membership.branch_links).joinedload(MembershipBranch.branch),
            )
            .order_by(Membership.created_at, Membership.id)
        ).unique()
    )


def create_membership(db: Session, context: TenantContext, payload: MembershipCreate) -> Membership:
    _ensure_owner(context)
    enforce_limit(db, context.company_id, "users")
    email = str(payload.email).strip().lower()
    # Do not reveal whether an email belongs to a user in a different tenant.
    if db.scalar(select(User.id).where(User.email == email)) is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "account_unavailable",
                "message": "No se pudo crear la cuenta con ese correo.",
            },
        )
    roles = _role_ids(db, context, payload.role_ids)
    branches = _branch_ids(db, context, payload.branch_ids)
    try:
        user = User(
            email=email, full_name=payload.full_name, password_hash=hash_password(payload.password)
        )
        db.add(user)
        db.flush()
        membership = Membership(company_id=context.company_id, user_id=user.id, status="active")
        db.add(membership)
        db.flush()
        db.add_all(
            [
                MembershipRole(
                    membership_id=membership.id, role_id=role.id, company_id=context.company_id
                )
                for role in roles
            ]
            + [
                MembershipBranch(
                    membership_id=membership.id, branch_id=branch_id, company_id=context.company_id
                )
                for branch_id in branches
            ]
        )
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "code": "account_unavailable",
                "message": "No se pudo crear la cuenta con esos datos.",
            },
        ) from exc
    created_membership_id = membership.id
    return _load_membership(db, context, created_membership_id)


def update_membership(
    db: Session, context: TenantContext, membership_id: UUID, payload: MembershipUpdate
) -> Membership:
    _ensure_owner(context)
    membership = db.scalar(
        select(Membership)
        .where(Membership.id == membership_id, Membership.company_id == context.company_id)
        .options(selectinload(Membership.role_links).joinedload(MembershipRole.role))
    )
    if membership is None:
        raise _not_found("membership_not_found", "No se encontró la cuenta del comercio.")
    if any(link.branch_id not in context.branch_ids for link in membership.branch_links):
        raise _not_found("membership_not_found", "No se encontró la cuenta del comercio.")
    has_owner = any(link.role.code == "owner" for link in membership.role_links)
    if payload.status is None and payload.role_ids is None and payload.branch_ids is None:
        raise HTTPException(
            status_code=422,
            detail={"code": "empty_update", "message": "Indica al menos un cambio."},
        )
    if membership.id == context.membership_id and payload.status == "suspended":
        raise HTTPException(
            status_code=409,
            detail={
                "code": "self_suspension_denied",
                "message": "No puedes suspender tu propia membresía.",
            },
        )
    if has_owner and payload.role_ids is not None:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "owner_protected",
                "message": "La membresía propietaria está protegida.",
            },
        )
    if payload.status == "suspended" and has_owner:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "owner_protected",
                "message": "No se puede suspender a una membresía propietaria.",
            },
        )
    if payload.status is not None:
        membership.status = payload.status
    if payload.role_ids is not None:
        roles = _role_ids(db, context, payload.role_ids)
        db.execute(delete(MembershipRole).where(MembershipRole.membership_id == membership.id))
        db.add_all(
            MembershipRole(
                membership_id=membership.id, role_id=role.id, company_id=context.company_id
            )
            for role in roles
        )
    if payload.branch_ids is not None:
        branches = _branch_ids(db, context, payload.branch_ids)
        db.execute(delete(MembershipBranch).where(MembershipBranch.membership_id == membership.id))
        db.add_all(
            MembershipBranch(
                membership_id=membership.id, branch_id=branch_id, company_id=context.company_id
            )
            for branch_id in branches
        )
    db.commit()
    return _load_membership(db, context, membership.id)


def list_roles(db: Session, context: TenantContext) -> list[Role]:
    _ensure_owner(context)
    return list(
        db.scalars(
            select(Role)
            .where(Role.company_id == context.company_id)
            .options(selectinload(Role.permission_links).joinedload(RolePermission.permission))
            .order_by(Role.code)
        ).unique()
    )


def list_permissions(db: Session, context: TenantContext) -> list[Permission]:
    _ensure_owner(context)
    return list(db.scalars(select(Permission).order_by(Permission.code)))


def list_accessible_branches(db: Session, context: TenantContext) -> list[Branch]:
    _ensure_owner(context)
    return list(
        db.scalars(
            select(Branch)
            .where(
                Branch.id.in_(context.branch_ids),
                Branch.company_id == context.company_id,
                Branch.status == "active",
            )
            .order_by(Branch.name)
        )
    )


def create_role(db: Session, context: TenantContext, payload: RoleCreate) -> Role:
    _ensure_owner(context)
    permissions = _permissions(db, payload.permission_codes)
    role = Role(
        company_id=context.company_id,
        code=f"custom_{uuid4().hex}",
        name=payload.name,
        description=payload.description,
    )
    role.permission_links.extend(
        RolePermission(permission=permission) for permission in permissions
    )
    db.add(role)
    db.commit()
    return _load_role(db, context, role.id)


def update_role(db: Session, context: TenantContext, role_id: UUID, payload: RoleUpdate) -> Role:
    _ensure_owner(context)
    role = db.scalar(
        select(Role)
        .where(Role.id == role_id, Role.company_id == context.company_id)
        .options(selectinload(Role.permission_links).joinedload(RolePermission.permission))
    )
    if role is None:
        raise _not_found("role_not_found", "No se encontró el rol del comercio.")
    if role.code in PROTECTED_ROLE_CODES:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "owner_role_protected",
                "message": "El rol del sistema no puede modificarse.",
            },
        )
    role.name = payload.name
    role.description = payload.description
    permissions = _permissions(db, payload.permission_codes)
    role.permission_links.clear()
    db.flush()
    role.permission_links.extend(
        RolePermission(permission=permission) for permission in permissions
    )
    db.commit()
    return _load_role(db, context, role.id)


def delete_role(db: Session, context: TenantContext, role_id: UUID) -> None:
    _ensure_owner(context)
    role = db.scalar(select(Role).where(Role.id == role_id, Role.company_id == context.company_id))
    if role is None:
        raise _not_found("role_not_found", "No se encontró el rol del comercio.")
    if role.code in PROTECTED_ROLE_CODES:
        raise HTTPException(
            status_code=409,
            detail={
                "code": "system_role_protected",
                "message": "Los roles del sistema no se pueden eliminar.",
            },
        )
    if (
        db.scalar(
            select(MembershipRole.membership_id).where(MembershipRole.role_id == role.id).limit(1)
        )
        is not None
    ):
        raise HTTPException(
            status_code=409,
            detail={
                "code": "role_in_use",
                "message": "Reasigna a los usuarios antes de eliminar este rol.",
            },
        )

    try:
        db.execute(delete(RolePermission).where(RolePermission.role_id == role.id))
        db.execute(delete(Role).where(Role.id == role.id, Role.company_id == context.company_id))
        db.commit()
    except IntegrityError as exc:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail={
                "code": "role_in_use",
                "message": "Reasigna a los usuarios antes de eliminar este rol.",
            },
        ) from exc


def _permissions(db: Session, codes: Sequence[str]) -> list[Permission]:
    normalized = list(dict.fromkeys(codes))
    selected = set(normalized)
    if selected.intersection(RESERVED_ROLE_PERMISSIONS):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "reserved_role_permission",
                "message": (
                    "La gestión de usuarios y roles corresponde al propietario y administrador."
                ),
            },
        )
    can_read_catalog = bool(selected.intersection({"catalog:read", "catalog:manage"}))
    can_read_clients = bool(selected.intersection({"clients:read", "clients:manage"}))
    if (
        selected.intersection({"inventory:read", "inventory:manage", "purchases:manage"})
        and not can_read_catalog
    ) or ("sales:manage" in selected and (not can_read_catalog or not can_read_clients)):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "role_permission_dependencies",
                "message": (
                    "Ventas requiere clientes y catálogo; inventario y compras requieren catálogo."
                ),
            },
        )
    permissions = (
        list(db.scalars(select(Permission).where(Permission.code.in_(normalized))))
        if normalized
        else []
    )
    if len(permissions) != len(normalized):
        raise HTTPException(
            status_code=422,
            detail={
                "code": "unknown_permission",
                "message": "La lista incluye un permiso desconocido.",
            },
        )
    return permissions


def _load_membership(db: Session, context: TenantContext, membership_id: UUID) -> Membership:
    return (
        db.execute(
            select(Membership)
            .where(Membership.id == membership_id, Membership.company_id == context.company_id)
            .options(
                selectinload(Membership.user),
                selectinload(Membership.role_links).joinedload(MembershipRole.role),
                selectinload(Membership.branch_links).joinedload(MembershipBranch.branch),
            )
        )
        .unique()
        .scalar_one()
    )


def _load_role(db: Session, context: TenantContext, role_id: UUID) -> Role:
    return (
        db.execute(
            select(Role)
            .where(Role.id == role_id, Role.company_id == context.company_id)
            .options(selectinload(Role.permission_links).joinedload(RolePermission.permission))
        )
        .unique()
        .scalar_one()
    )


def membership_response(membership: Membership) -> dict[str, object]:
    return {
        "id": membership.id,
        "user_id": membership.user_id,
        "email": membership.user.email,
        "full_name": membership.user.full_name,
        "status": membership.status,
        "role_ids": [link.role_id for link in membership.role_links],
        "role_names": [link.role.name for link in membership.role_links],
        "branch_ids": [link.branch_id for link in membership.branch_links],
        "branch_names": [link.branch.name for link in membership.branch_links],
        "created_at": membership.created_at,
    }


def role_response(role: Role) -> dict[str, object]:
    return {
        "id": role.id,
        "code": role.code,
        "name": role.name,
        "description": role.description,
        "permission_codes": sorted(link.permission.code for link in role.permission_links),
        "permission_names": sorted(link.permission.name for link in role.permission_links),
        "is_system": role.code in PROTECTED_ROLE_CODES,
    }


def permission_response(permission: Permission) -> dict[str, object]:
    return {"code": permission.code, "name": permission.name, "description": permission.description}


def branch_response(branch: Branch) -> dict[str, object]:
    return {"id": branch.id, "name": branch.name, "code": branch.code}
