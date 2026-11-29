from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest
from jwt import InvalidTokenError

from app.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)


def test_argon2_hash_verifies_without_storing_plaintext() -> None:
    password = "correct-horse-21"
    password_hash = hash_password(password)
    assert password_hash != password
    assert password_hash.startswith("$argon2id$")
    assert verify_password(password, password_hash)
    assert not verify_password("incorrect", password_hash)


def test_jwt_round_trip_binds_user_to_membership(settings) -> None:
    user_id, membership_id = uuid4(), uuid4()
    token, expiry = create_access_token(
        user_id=user_id, membership_id=membership_id, settings=settings
    )
    assert expiry == settings.access_token_expire_minutes * 60
    assert decode_access_token(token, settings) == (user_id, membership_id)


def test_jwt_expiration_is_rejected(settings) -> None:
    issued = datetime.now(UTC) - timedelta(hours=1)
    token, _ = create_access_token(
        user_id=uuid4(), membership_id=uuid4(), settings=settings, now=issued
    )
    with pytest.raises(InvalidTokenError):
        decode_access_token(token, settings)
