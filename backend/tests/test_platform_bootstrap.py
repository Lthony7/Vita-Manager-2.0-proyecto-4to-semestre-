from pydantic import SecretStr
from sqlalchemy import func, select

from app.core.security import verify_password
from app.db.models import Company, Membership, PlatformAccess, PlatformAuditEvent, User
from app.modules.identity.schemas import InitialSetupRequest
from app.modules.identity.service import create_initial_owners, initial_setup_available


def test_initial_setup_creates_platform_administrators_without_a_business(db_factory, settings):
    settings.initial_admin_setup_key = SecretStr("s" * 48)
    payload = InitialSetupRequest.model_validate(
        {
            "setup_key": "s" * 48,
            "owners": [
                {
                    "email": f"founder{index}@example.com",
                    "full_name": f"Founder {index}",
                    "password": f"unique-password-{index}",
                }
                for index in range(3)
            ],
        }
    )
    with db_factory() as db:
        assert initial_setup_available(db, settings)
        create_initial_owners(payload, db, settings)
        assert not initial_setup_available(db, settings)
        assert db.scalar(select(func.count()).select_from(Company)) == 0
        assert db.scalar(select(func.count()).select_from(Membership)) == 0
        users = list(db.scalars(select(User).order_by(User.email)))
        assert len(users) == 3
        assert all(
            verify_password(f"unique-password-{index}", user.password_hash)
            for index, user in enumerate(users)
        )
        assert db.scalar(select(func.count()).select_from(PlatformAccess)) == 3
        assert db.scalar(select(func.count()).select_from(PlatformAuditEvent)) == 3
