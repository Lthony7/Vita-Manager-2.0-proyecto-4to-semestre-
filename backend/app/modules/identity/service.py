from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.core.config import Settings
from app.core.security import create_access_token, verify_password
from app.db.models import Membership, User
from app.modules.identity.schemas import MembershipOption, TokenRequest, TokenResponse


def issue_user_token(
    payload: TokenRequest, db: Session, settings: Settings
) -> TokenResponse | list[MembershipOption]:
    email = str(payload.email).strip().lower()
    user = db.execute(select(User).where(User.email == email)).scalar_one_or_none()
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail={"code": "invalid_credentials", "message": "Correo o contraseña incorrectos."},
            headers={"WWW-Authenticate": "Bearer"},
        )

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
