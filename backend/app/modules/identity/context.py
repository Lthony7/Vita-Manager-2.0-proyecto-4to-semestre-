from collections.abc import Callable
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.config import Settings, get_settings
from app.core.security import decode_access_token
from app.db.models import Membership, MembershipBranch, MembershipRole, Role, RolePermission
from app.db.session import get_db
from app.modules.subscriptions.service import (
    FEATURE_LABELS,
    effective_subscription,
    feature_for_permission,
    subscription_inactive,
)

bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True, slots=True)
class TenantContext:
    user_id: UUID
    membership_id: UUID
    company_id: UUID
    company_name: str
    branch_ids: frozenset[UUID]
    role_codes: frozenset[str]
    permissions: frozenset[str]
    subscription_status: str = "unsubscribed"
    features: frozenset[str] | None = None


def get_current_tenant_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> TenantContext:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail={"code": "invalid_token", "message": "Se requiere una sesión válida."},
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        user_id, membership_id = decode_access_token(credentials.credentials, settings)
    except InvalidTokenError as exc:
        raise unauthorized from exc

    statement = (
        select(Membership)
        .where(
            Membership.id == membership_id,
            Membership.user_id == user_id,
            Membership.status == "active",
        )
        .options(
            joinedload(Membership.company),
            joinedload(Membership.user),
            selectinload(Membership.role_links)
            .joinedload(MembershipRole.role)
            .selectinload(Role.permission_links)
            .joinedload(RolePermission.permission),
            selectinload(Membership.branch_links).joinedload(MembershipBranch.branch),
        )
    )
    membership = db.execute(statement).unique().scalar_one_or_none()
    if membership is None or not membership.user.is_active or membership.company.status != "active":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={"code": "inactive_membership", "message": "La membresía no está activa."},
        )

    roles = {link.role.code for link in membership.role_links}
    permissions = {
        permission_link.permission.code
        for role_link in membership.role_links
        for permission_link in role_link.role.permission_links
    }
    branches = {
        link.branch_id for link in membership.branch_links if link.branch.status == "active"
    }
    effective = effective_subscription(db, membership.company_id)
    if not effective.allowed:
        raise subscription_inactive()
    return TenantContext(
        user_id=membership.user_id,
        membership_id=membership.id,
        company_id=membership.company_id,
        company_name=membership.company.legal_name,
        branch_ids=frozenset(branches),
        role_codes=frozenset(roles),
        permissions=frozenset(permissions),
        subscription_status=effective.status,
        features=effective.features,
    )


def require_permission(permission_code: str) -> Callable[..., TenantContext]:
    def dependency(
        context: TenantContext = Depends(get_current_tenant_context),
    ) -> TenantContext:
        feature = feature_for_permission(permission_code)
        if feature and context.features is not None and feature not in context.features:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "module_not_in_plan",
                    "message": f"Tu plan no incluye el módulo: {FEATURE_LABELS[feature]}.",
                },
            )
        allowed = permission_code in context.permissions or (
            permission_code.endswith(":read")
            and permission_code.replace(":read", ":manage") in context.permissions
        )
        if not allowed and not context.role_codes.intersection(
            {"owner", "manager", "administrador"}
        ):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail={
                    "code": "permission_denied",
                    "message": "No tienes permiso para esta acción.",
                },
            )
        return context

    return dependency
