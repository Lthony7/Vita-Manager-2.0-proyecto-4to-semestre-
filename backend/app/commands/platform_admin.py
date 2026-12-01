"""Aprovisionamiento explícito por un operador con acceso al servidor."""

import argparse
import getpass
import sys

from fastapi import HTTPException
from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import PlatformAccess, User
from app.db.session import get_session_factory
from app.modules.identity.schemas import InitialOwner
from app.modules.platform.schemas import AccessUpdate, PlatformRole
from app.modules.platform.service import lock_platform_changes, set_access


def provision_account(
    db: Session,
    *,
    email: str,
    role: PlatformRole,
    reason: str,
    full_name: str | None = None,
    password: str | None = None,
) -> PlatformAccess:
    email = str(TypeAdapter(EmailStr).validate_python(email.strip().lower()))
    payload = AccessUpdate(role=role, is_active=True, reason=reason)
    lock_platform_changes(db)
    user = db.scalar(select(User).where(User.email == email))
    if user is None:
        if full_name is None or password is None:
            raise ValueError("Una cuenta nueva requiere nombre y contraseña")
        data = InitialOwner(email=email, full_name=full_name, password=password)
        user = User(
            email=str(data.email),
            full_name=data.full_name,
            password_hash=hash_password(data.password),
        )
        db.add(user)
        db.flush()
    elif password is not None or full_name is not None:
        raise ValueError(
            "Este comando no cambia la identidad ni la contraseña de una cuenta existente"
        )
    return set_access(db, user.id, payload, actor=None)


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Habilita acceso global explícito; no crea una empresa ni membresía comercial."
    )
    parser.add_argument("--email", required=True)
    parser.add_argument("--role", choices=["administrator", "auditor"], default="administrator")
    parser.add_argument("--reason", required=True)
    args = parser.parse_args()
    if not sys.stdin.isatty():
        print(
            "Ejecuta este comando en una terminal interactiva; "
            "no recibe contraseñas por argumentos ni tuberías."
        )
        return 2
    try:
        email = str(TypeAdapter(EmailStr).validate_python(args.email.strip().lower()))
        with get_session_factory()() as db:
            exists = db.scalar(select(User.id).where(User.email == email)) is not None
            print(f"Acceso global solicitado para {email}; perfil: {args.role}.")
            if (
                input("Confirma que DATABASE_URL apunta al entorno deseado escribiendo HABILITAR: ")
                != "HABILITAR"
            ):
                print("Operación cancelada.")
                return 1
            full_name = input("Nombre completo: ") if not exists else None
            password = (
                getpass.getpass("Contraseña nueva (mínimo 12 caracteres): ") if not exists else None
            )
            if password is not None and password != getpass.getpass("Repite la contraseña: "):
                print("Las contraseñas no coinciden.")
                return 2
            provision_account(
                db,
                email=email,
                role=args.role,
                reason=args.reason,
                full_name=full_name,
                password=password,
            )
            db.commit()
        print(
            "Acceso global habilitado y auditado. "
            "La contraseña existente, si la había, se conserva."
        )
        return 0
    except (ValidationError, ValueError):
        print("Datos no válidos. Revisa correo, nombre, motivo y longitud de contraseña.")
    except HTTPException as exc:
        print(
            exc.detail["message"]
            if isinstance(exc.detail, dict)
            else "No se pudo habilitar el acceso."
        )
    except (SQLAlchemyError, RuntimeError):
        print(
            "No se pudo completar la operación. Revisa configuración, conexión "
            "y migraciones; no se guardó el cambio."
        )
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
