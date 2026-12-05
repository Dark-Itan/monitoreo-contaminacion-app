"""Providers y dependencias de FastAPI para auth."""
from __future__ import annotations

from collections.abc import Callable
from uuid import UUID

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from src.core.database import UnitOfWork, get_uow
from src.core.exceptions import ForbiddenError, UnauthorizedError
from src.core.security import decode_access_token
from src.features.auth.application.services import AuthService
from src.features.auth.domain.entities import Role, User
from src.features.auth.domain.errors import InactiveUserError
from src.features.auth.infrastructure.repository import SqlAlchemyUserRepository

# Login por JSON (contrato), pero el token se envia como Bearer.
# HTTPBearer permite usar el boton Authorize de /docs.
bearer_scheme = HTTPBearer(
    auto_error=False,
    description="JWT obtenido en POST /api/v1/auth/login",
)


def get_user_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyUserRepository:
    return SqlAlchemyUserRepository(uow.session)


def get_auth_service(
    users: SqlAlchemyUserRepository = Depends(get_user_repository),
) -> AuthService:
    return AuthService(users)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    uow: UnitOfWork = Depends(get_uow),
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise UnauthorizedError(
            "Token de autenticacion ausente",
            code="MISSING_TOKEN",
        )

    payload = decode_access_token(credentials.credentials)
    try:
        user_id = UUID(str(payload["sub"]))
    except (KeyError, TypeError, ValueError) as exc:
        raise UnauthorizedError("Token invalido", code="INVALID_TOKEN") from exc

    user = SqlAlchemyUserRepository(uow.session).get_by_id(user_id)
    if user is None:
        raise UnauthorizedError("El usuario del token no existe", code="USER_NOT_FOUND")
    if not user.is_active:
        raise InactiveUserError()
    return user


def require_roles(*roles: Role) -> Callable[..., User]:
    allowed = {role.value for role in roles}

    def dependency(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role.value not in allowed:
            raise ForbiddenError(
                "No tiene permisos para realizar esta accion",
                code="INSUFFICIENT_ROLE",
            )
        return current_user

    return dependency
