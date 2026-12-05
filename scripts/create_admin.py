"""Crea el primer usuario administrador (bootstrap).

Uso:
    py -m scripts.create_admin --email admin@monitoreo.local --full-name "Administrador"
    py -m scripts.create_admin --email ... --password "..." --full-name "..."

Si no se pasa --password, se solicita de forma interactiva.
El script es idempotente: si el email ya existe, no modifica nada.
"""
from __future__ import annotations

import argparse
import getpass
import sys

from pydantic import ValidationError

from src.core.database import SessionLocal
from src.features.auth.application.schemas import RegisterRequest
from src.features.auth.application.services import AuthService
from src.features.auth.domain.entities import Role
from src.features.auth.infrastructure.repository import SqlAlchemyUserRepository


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Crea el primer usuario admin")
    parser.add_argument("--email", required=True, help="Email del admin")
    parser.add_argument("--password", help="Password (si se omite, se solicita)")
    parser.add_argument(
        "--full-name",
        required=True,
        dest="full_name",
        help="Nombre completo",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    password = args.password or getpass.getpass("Password del admin: ")

    try:
        data = RegisterRequest(
            email=args.email,
            password=password,
            full_name=args.full_name,
            role=Role.ADMIN,
        )
    except ValidationError as exc:
        print("Datos invalidos:", file=sys.stderr)
        for error in exc.errors():
            location = ".".join(str(part) for part in error["loc"])
            print(f"  - {location}: {error['msg']}", file=sys.stderr)
        return 2

    with SessionLocal() as session:
        repository = SqlAlchemyUserRepository(session)
        service = AuthService(repository)

        if repository.get_by_email(str(data.email)) is not None:
            print(f"El usuario {data.email} ya existe. No se modifico nada.")
            return 0

        user = service.register(
            email=str(data.email),
            password=data.password,
            full_name=data.full_name,
            role=data.role,
        )
        session.commit()
        print(f"Admin creado: {user.email} (id={user.id})")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
