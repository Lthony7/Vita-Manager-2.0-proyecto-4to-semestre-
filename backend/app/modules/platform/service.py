from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from fastapi import HTTPException
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core.config import Settings
from app.core.security import (
    create_platform_token,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.db.models import PlatformAccess, PlatformAuditEvent, User
from app.modules.identity.schemas import TokenResponse
from app.modules.platform.context import PlatformContext, ensure_administrator, validate_access
from app.modules.platform.schemas import AccessUpdate, PlatformLogin

_dummy_hash = hash_password("platform-timing-only-not-an-account")


def record_platform_event(
    db: Session,
    actor: PlatformContext | None,
    action: str,
    entity_id: UUID,
    reason: str,
    details: dict[str, Any] | None = None,
    entity_type: str = "platform_access",
) -> None:
    db.add(
        PlatformAuditEvent(
            actor_user_id=actor.user_id if actor else None,
            source="api" if actor else "operator_cli",
            action=action,
            entity_type=entity_type,
            entity_id=entity_id,
            reason=reason,
            details=details or {},
        )
    )


def lock_platform_changes(db: Session) -> None:
    # Serialize grants, demotions and revocations, including the first grant.
    # SQLite is supported for sequential tests only; production uses PostgreSQL.
    if db.get_bind().dialect.name == "postgresql":
        db.execute(text("SELECT pg_advisory_xact_lock(763492018441)"))
    db.expire_all()


def authorize_change(db: Session, actor: PlatformContext) -> PlatformContext:
    lock_platform_changes(db)
    actor = validate_access(db, actor.user_id, actor.version)
    ensure_administrator(actor)
    return actor


def set_access(
    db: Session,
    user_id: UUID,
    payload: AccessUpdate,
    actor: PlatformContext | None,
) -> PlatformAccess:
    lock_platform_changes(db)
    if actor:
        actor = validate_access(db, actor.user_id, actor.version)
        ensure_administrator(actor)
    user = db.get(User, user_id)
    if user is None:
        raise HTTPException(
            404, detail={"code": "user_not_found", "message": "No se encontró la cuenta."}
        )
    if payload.is_active and not user.is_active:
        raise HTTPException(
            409,
            detail={
                "code": "inactive_user",
                "message": "La identidad del usuario está desactivada.",
            },
        )
    access = db.get(PlatformAccess, user_id)
    if access and access.role == payload.role and access.is_active == payload.is_active:
        return access
    if actor and actor.user_id == user_id:
        raise HTTPException(
            409,
            detail={
                "code": "self_access_change_denied",
                "message": "Otro administrador debe cambiar tu acceso global.",
            },
        )
    removing_admin = (
        access
        and access.is_active
        and access.role == "administrator"
        and (not payload.is_active or payload.role != "administrator")
    )
    if removing_admin and user.is_active:
        admins = (
            db.scalar(
                select(func.count())
                .select_from(PlatformAccess)
                .join(User)
                .where(
                    PlatformAccess.role == "administrator",
                    PlatformAccess.is_active.is_(True),
                    User.is_active.is_(True),
                )
            )
            or 0
        )
        if admins <= 1:
            raise HTTPException(
                409,
                detail={
                    "code": "last_platform_administrator",
                    "message": "Debe permanecer al menos un administrador activo.",
                },
            )
    before = {"role": access.role, "is_active": access.is_active} if access else None
    if access is None:
        access = PlatformAccess(user_id=user_id, role=payload.role, is_active=payload.is_active)
        db.add(access)
    else:
        access.role = payload.role
        access.is_active = payload.is_active
        access.token_version += 1
        access.failed_attempts = 0
        access.blocked_until = None
    db.flush()
    record_platform_event(
        db,
        actor,
        "access_updated" if before else "access_granted",
        user_id,
        payload.reason,
        {"before": before, "after": {"role": payload.role, "is_active": payload.is_active}},
    )
    return access


def login_platform(db: Session, payload: PlatformLogin, settings: Settings) -> TokenResponse:
    user = db.scalar(select(User).where(User.email == str(payload.email)))
    access = (
        db.scalar(select(PlatformAccess).where(PlatformAccess.user_id == user.id).with_for_update())
        if user
        else None
    )
    # Hash verification is performed for nonexistent and non-platform identities too.
    valid = verify_password(payload.password, user.password_hash if user else _dummy_hash)
    now = datetime.now(UTC)
    blocked_until = access.blocked_until if access else None
    if blocked_until and blocked_until.tzinfo is None:
        blocked_until = blocked_until.replace(tzinfo=UTC)
    blocked = blocked_until is not None and blocked_until > now
    if not user or not access or not user.is_active or not access.is_active or not valid or blocked:
        if access and access.is_active and not blocked and not valid:
            access.failed_attempts = (0 if blocked_until else access.failed_attempts) + 1
            access.blocked_until = (
                now + timedelta(minutes=15) if access.failed_attempts >= 5 else None
            )
            db.commit()
        raise HTTPException(
            401,
            detail={
                "code": "invalid_credentials",
                "message": "No se pudo iniciar sesión con esas credenciales. "
                "Si repetiste varios intentos, espera 15 minutos.",
            },
            headers={"WWW-Authenticate": "Bearer"},
        )
    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
    access.failed_attempts = 0
    access.blocked_until = None
    token, ttl = create_platform_token(
        user_id=user.id, version=access.token_version, settings=settings
    )
    actor = PlatformContext(user.id, access.role, access.token_version)
    record_platform_event(db, actor, "login_succeeded", user.id, "Inicio de sesión global")
    db.commit()
    return TokenResponse(access_token=token, expires_in=ttl)


def logout_platform(db: Session, actor: PlatformContext) -> None:
    lock_platform_changes(db)
    actor = validate_access(db, actor.user_id, actor.version)
    access = db.get(PlatformAccess, actor.user_id)
    assert access is not None
    access.token_version += 1
    record_platform_event(
        db,
        actor,
        "sessions_revoked",
        actor.user_id,
        "Cierre de todas las sesiones globales de la cuenta",
    )
    db.commit()
