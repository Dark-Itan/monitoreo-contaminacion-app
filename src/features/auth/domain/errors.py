"""Errores de negocio del feature auth."""
from __future__ import annotations

from src.core.exceptions import ConflictError, ForbiddenError, UnauthorizedError


class InvalidCredentialsError(UnauthorizedError):
    code = "INVALID_CREDENTIALS"
    default_message = "Email o password incorrectos"


class EmailAlreadyRegisteredError(ConflictError):
    code = "EMAIL_ALREADY_REGISTERED"
    default_message = "El email ya esta registrado"


class InactiveUserError(ForbiddenError):
    code = "INACTIVE_USER"
    default_message = "El usuario esta inactivo"


class UserNotFoundError(UnauthorizedError):
    code = "USER_NOT_FOUND"
    default_message = "El usuario no existe"
