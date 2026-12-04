import os
from collections.abc import Generator
from uuid import uuid4

# Tests never inherit application credentials/configuration from the developer's .env.
os.environ["APP_ENVIRONMENT"] = "test"
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ["JWT_SECRET_KEY"] = "test-only-secret-with-more-than-32-characters"
os.environ["INITIAL_ADMIN_SETUP_KEY"] = ""
os.environ["CORS_ORIGINS"] = '["https://web.example.test"]'

import pytest
from database_support import migrate, test_database_url
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, event, select, text
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.core.security import hash_password
from app.db.base import Base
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
from app.db.session import get_db
from app.main import app


@pytest.fixture
def settings() -> Settings:
    return Settings(
        _env_file=None,
        database_url="sqlite+pysqlite:///:memory:",
        jwt_secret_key="test-only-secret-with-more-than-32-characters",
    )


@pytest.fixture
def db_factory() -> Generator[sessionmaker[Session], None, None]:
    test_url = test_database_url()
    if test_url is not None:
        schema = f"test_{uuid4().hex}"
        admin = create_engine(test_url, hide_parameters=True)
        with admin.begin() as connection:
            connection.execute(text(f'CREATE SCHEMA "{schema}"'))
        engine = create_engine(
            test_url, hide_parameters=True, connect_args={"options": f"-csearch_path={schema}"}
        )
        try:
            with engine.begin() as connection:
                migrate(connection)
            yield sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
        finally:
            engine.dispose()
            with admin.begin() as connection:
                connection.execute(text(f'DROP SCHEMA "{schema}" CASCADE'))
            admin.dispose()
        return
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def enable_foreign_keys(dbapi_connection, connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    Base.metadata.create_all(engine)
    factory = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)
    try:
        yield factory
    finally:
        # Disposing the only pool destroys this in-memory database, including
        # self-referencing reversal rows. Keep foreign keys enabled in all tests.
        engine.dispose()


@pytest.fixture
def client(
    settings: Settings, db_factory: sessionmaker[Session]
) -> Generator[TestClient, None, None]:
    def override_db() -> Generator[Session, None, None]:
        session = db_factory()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_db
    app.dependency_overrides[get_settings] = lambda: settings
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def identity_data(db_factory: sessionmaker[Session]):
    with db_factory() as db:
        company_a = Company(legal_name="Comercio Norte", tax_id="1790000000001")
        company_b = Company(legal_name="Comercio Sur", tax_id="1790000000002")
        user = User(
            email="owner@example.com",
            full_name="Comercio Owner",
            password_hash=hash_password("correct-horse-21"),
        )
        db.add_all([company_a, company_b, user])
        db.flush()

        branch_a = Branch(company_id=company_a.id, code="MAIN", name="Principal")
        branch_a_hidden = Branch(company_id=company_a.id, code="SECOND", name="Secundaria")
        branch_b = Branch(company_id=company_b.id, code="MAIN", name="Principal")
        membership_a = Membership(company_id=company_a.id, user_id=user.id, status="active")
        membership_b = Membership(company_id=company_b.id, user_id=user.id, status="active")
        role_a = Role(company_id=company_a.id, code="owner", name="Propietario")
        role_b = Role(company_id=company_b.id, code="owner", name="Propietario")
        custom_role = Role(company_id=company_a.id, code="custom_fixture", name="Vendedor")
        permission = Permission(code="company:read", name="Leer comercio")
        db.add_all(
            [
                branch_a,
                branch_a_hidden,
                branch_b,
                membership_a,
                membership_b,
                role_a,
                role_b,
                custom_role,
                permission,
            ]
        )
        for code in (
            "clients:manage",
            "clients:read",
            "catalog:manage",
            "catalog:read",
            "inventory:manage",
            "inventory:read",
            "sales:manage",
            "purchases:manage",
            "cash:manage",
            "expenses:manage",
            "reports:read",
            "users:manage",
            "roles:manage",
        ):
            if db.scalar(select(Permission).where(Permission.code == code)) is None:
                db.add(Permission(code=code, name=code))
        db.flush()
        db.add_all(
            [
                MembershipBranch(
                    membership_id=membership_a.id, branch_id=branch_a.id, company_id=company_a.id
                ),
                MembershipBranch(
                    membership_id=membership_b.id, branch_id=branch_b.id, company_id=company_b.id
                ),
                MembershipRole(
                    membership_id=membership_a.id, role_id=role_a.id, company_id=company_a.id
                ),
                MembershipRole(
                    membership_id=membership_b.id, role_id=role_b.id, company_id=company_b.id
                ),
                RolePermission(role_id=role_a.id, permission_id=permission.id),
            ]
        )
        db.commit()
        return {
            "user_id": user.id,
            "company_a": company_a.id,
            "company_b": company_b.id,
            "membership_a": membership_a.id,
            "membership_b": membership_b.id,
            "branch_a": branch_a.id,
            "branch_a_hidden": branch_a_hidden.id,
            "branch_b": branch_b.id,
            "custom_role": custom_role.id,
        }
