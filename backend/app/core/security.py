from datetime import UTC, datetime, timedelta
from uuid import UUID

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from jwt import InvalidTokenError

from app.core.config import Settings

_password_hasher = PasswordHasher()


def _jwt_secret(settings: Settings) -> str:
    if settings.jwt_secret_key is None:
        raise RuntimeError("JWT_SECRET_KEY no está configurada")
    return settings.jwt_secret_key.get_secret_value()


def hash_password(password: str) -> str:
    if not password:
        raise ValueError("La contraseña no puede estar vacía")
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerificationError, VerifyMismatchError):
        return False


def create_access_token(
    *, user_id: UUID, membership_id: UUID, settings: Settings, now: datetime | None = None
) -> tuple[str, int]:
    issued_at = now or datetime.now(UTC)
    expires_at = issued_at + timedelta(minutes=settings.access_token_expire_minutes)
    claims = {
        "sub": str(user_id),
        "mid": str(membership_id),
        "iss": settings.jwt_issuer,
        "iat": issued_at,
        "exp": expires_at,
    }
    token = jwt.encode(
        claims,
        _jwt_secret(settings),
        algorithm=settings.jwt_algorithm,
    )
    return token, settings.access_token_expire_minutes * 60


def decode_access_token(token: str, settings: Settings) -> tuple[UUID, UUID]:
    claims = jwt.decode(
        token,
        _jwt_secret(settings),
        algorithms=[settings.jwt_algorithm],
        issuer=settings.jwt_issuer,
        options={"require": ["sub", "mid", "iss", "iat", "exp"]},
    )
    try:
        return UUID(claims["sub"]), UUID(claims["mid"])
    except (KeyError, TypeError, ValueError) as exc:
        raise InvalidTokenError("Token claims are invalid") from exc
