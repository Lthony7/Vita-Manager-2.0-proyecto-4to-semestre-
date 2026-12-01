from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jwt import InvalidTokenError
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.security import decode_platform_token
from app.db.models import PlatformAccess, User
from app.db.session import get_db

platform_bearer = HTTPBearer(auto_error=False, scheme_name="PlatformBearer")


@dataclass(frozen=True)
class PlatformContext:
    user_id: UUID
    role: str
    version: int


def invalid_platform_session() -> HTTPException:
    return HTTPException(
        401,
        detail={
            "code": "invalid_platform_session",
            "message": "Inicia sesión en la administración de plataforma.",
        },
        headers={"WWW-Authenticate": "Bearer"},
    )


def validate_access(db: Session, user_id: UUID, version: int) -> PlatformContext:
    access = db.get(PlatformAccess, user_id)
    user = db.get(User, user_id)
    if (
        not access
        or not user
        or not user.is_active
        or not access.is_active
        or access.token_version != version
    ):
        raise invalid_platform_session()
    return PlatformContext(user_id=user_id, role=access.role, version=version)


def get_platform_context(
    credentials: HTTPAuthorizationCredentials | None = Depends(platform_bearer),
    db: Session = Depends(get_db),
    settings: Settings = Depends(get_settings),
) -> PlatformContext:
    if credentials is None:
        raise invalid_platform_session()
    try:
        user_id, version = decode_platform_token(credentials.credentials, settings)
    except InvalidTokenError as exc:
        raise invalid_platform_session() from exc
    return validate_access(db, user_id, version)


def ensure_administrator(context: PlatformContext) -> None:
    if context.role != "administrator":
        raise HTTPException(
            403,
            detail={
                "code": "platform_permission_denied",
                "message": "Esta acción requiere un administrador de plataforma.",
            },
        )
