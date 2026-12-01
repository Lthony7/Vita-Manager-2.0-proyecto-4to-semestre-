import secrets

from fastapi import HTTPException, status
from sqlalchemy import func, select, text
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.core.security import (
    create_access_token,
    hash_password,
    password_needs_rehash,
    verify_password,
)
from app.db.models import (
    Branch,
    Company,
    Membership,
    MembershipBranch,
    MembershipRole,
    Permission,
    Role,
    RolePermission,
    User,
)
from app.modules.identity.schemas import (
    InitialSetupRequest,
    MembershipOption,
    TokenRequest,
    TokenResponse,
)

_dummy_hash = hash_password("traceflow-non-account-timing-check")


def initial_setup_available(db: Session, settings: Settings) -> bool:
    if settings.initial_admin_setup_key is None:
        return False
    return db.scalar(select(func.count()).select_from(User)) == 0


def create_initial_owners(payload: InitialSetupRequest, db: Session, settings: Settings) -> None:
    configured_key = settings.initial_admin_setup_key
    if configured_key is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail={
                "code": "initial_setup_unavailable",
                "message": "El alta inicial está cerrada.",
            },
        )
    if not secrets.compare_digest(
        payload.setup_key.encode("utf-8"), configured_key.get_secret_value().encode("utf-8")
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "invalid_setup_key",
                "message": "La clave de configuración no es válida.",
            },
        )

    try:
        # Serialize first-run attempts on PostgreSQL; only one request can provision the tenant.
        if db.get_bind().dialect.name == "postgresql":
            db.execute(text("SELECT pg_advisory_xact_lock(731942018)"))
        if db.scalar(select(func.count()).select_from(User)) != 0:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={
                    "code": "initial_setup_completed",
                    "message": "El alta inicial ya fue completada.",
                },
            )

        emails = [str(owner.email).lower() for owner in payload.owners]
        if len(set(emails)) != 3:
            raise HTTPException(
                status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
                detail={
                    "code": "duplicate_owner_email",
                    "message": "Cada propietario debe usar un correo distinto.",
                },
            )

        company = Company(legal_name=payload.company_name)
        db.add(company)
        db.flush()
        branch = Branch(
            company_id=company.id,
            code=payload.branch_code,
            name=payload.branch_name,
        )
        role = Role(company_id=company.id, code="owner", name="Propietario")
        db.add_all([branch, role])
        db.flush()

        permissions = list(db.scalars(select(Permission)))
        db.add_all(
            RolePermission(role_id=role.id, permission_id=permission.id)
            for permission in permissions
        )

        for owner in payload.owners:
            user = User(
                email=str(owner.email).lower(),
                full_name=owner.full_name,
                password_hash=hash_password(owner.password),
            )
            db.add(user)
            db.flush()
            membership = Membership(company_id=company.id, user_id=user.id)
            db.add(membership)
            db.flush()
            db.add_all(
                [
                    MembershipRole(
                        membership_id=membership.id,
                        role_id=role.id,
                        company_id=company.id,
                    ),
                    MembershipBranch(
                        membership_id=membership.id,
                        branch_id=branch.id,
                        company_id=company.id,
                    ),
                ]
            )
        db.commit()
    except Exception:
        db.rollback()
        raise


def issue_user_token(
    payload: TokenRequest, db: Session, settings: Settings
) -> TokenResponse | list[MembershipOption]:
    email = str(payload.email).strip().lower()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    valid_password = verify_password(payload.password, user.password_hash if user else _dummy_hash)
    if user is None or not user.is_active or not valid_password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_credentials", "message": "Correo o contraseña incorrectos."},
            headers={"WWW-Authenticate": "Bearer"},
        )

    if password_needs_rehash(user.password_hash):
        user.password_hash = hash_password(payload.password)
        db.commit()

    memberships = (
        db.execute(
            select(Membership)
            .where(Membership.user_id == user.id, Membership.status == "active")
            .options(joinedload(Membership.company))
            .order_by(Membership.created_at, Membership.id)
        )
        .scalars()
        .all()
    )
    memberships = [
        membership for membership in memberships if membership.company.status == "active"
    ]

    if payload.membership_id is None and len(memberships) > 1:
        return [
            MembershipOption(
                membership_id=membership.id,
                company_id=membership.company_id,
                company_name=membership.company.legal_name,
            )
            for membership in memberships
        ]
    if payload.membership_id is None and not memberships:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "no_active_membership",
                "message": "La cuenta no tiene empresas activas.",
            },
        )

    membership: Membership | None = (
        next((item for item in memberships if item.id == payload.membership_id), None)
        if payload.membership_id is not None
        else memberships[0]
    )
    if membership is None:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail={
                "code": "invalid_membership",
                "message": "La membresía no pertenece a esta cuenta.",
            },
        )

    token, expires_in = create_access_token(
        user_id=user.id, membership_id=membership.id, settings=settings
    )
    return TokenResponse(access_token=token, expires_in=expires_in)
