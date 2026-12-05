"""Excepciones de aplicacion y manejo centralizado de errores.

Formato de error del contrato:
    { "detail": "...", "code": "...", "fields": { ... } }

Los routers no arman respuestas de error: lanzan AppError (o una subclase)
y el handler global se encarga del resto.
"""
from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from sqlalchemy.exc import IntegrityError
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Error de negocio con codigo estable para el frontend."""

    status_code: int = 400
    code: str = "APP_ERROR"
    default_message: str = "Error de aplicacion"

    def __init__(
        self,
        message: str | None = None,
        *,
        code: str | None = None,
        status_code: int | None = None,
        fields: dict[str, str] | None = None,
    ) -> None:
        self.message = message or self.default_message
        self.code = code or self.code
        self.status_code = status_code or self.status_code
        self.fields = fields or {}
        super().__init__(self.message)


class BadRequestError(AppError):
    status_code = 400
    code = "BAD_REQUEST"
    default_message = "Solicitud invalida"


class UnauthorizedError(AppError):
    status_code = 401
    code = "UNAUTHORIZED"
    default_message = "No autenticado"


class ForbiddenError(AppError):
    status_code = 403
    code = "FORBIDDEN"
    default_message = "No tiene permisos para realizar esta accion"


class NotFoundError(AppError):
    status_code = 404
    code = "NOT_FOUND"
    default_message = "Recurso no encontrado"


class ConflictError(AppError):
    """Se usa 400 para respetar los codigos listados en el contrato."""

    status_code = 400
    code = "CONFLICT"
    default_message = "El recurso ya existe o entra en conflicto"


class ValidationAppError(AppError):
    status_code = 422
    code = "VALIDATION_ERROR"
    default_message = "Datos invalidos"


class ServiceUnavailableError(AppError):
    status_code = 503
    code = "SERVICE_UNAVAILABLE"
    default_message = "Servicio no disponible"


def _error_response(
    status_code: int,
    detail: str,
    code: str,
    fields: dict[str, Any] | None = None,
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"detail": detail, "code": code, "fields": fields or {}},
    )


def _http_code(status_code: int) -> str:
    return {
        400: "BAD_REQUEST",
        401: "UNAUTHORIZED",
        403: "FORBIDDEN",
        404: "NOT_FOUND",
        405: "METHOD_NOT_ALLOWED",
        409: "CONFLICT",
        422: "VALIDATION_ERROR",
        500: "INTERNAL_ERROR",
        503: "SERVICE_UNAVAILABLE",
    }.get(status_code, "HTTP_ERROR")


def _validation_fields(exc: RequestValidationError) -> dict[str, str]:
    fields: dict[str, str] = {}
    for error in exc.errors():
        location = [str(part) for part in error.get("loc", ())]
        if location and location[0] in {"body", "query", "path", "header", "cookie"}:
            location = location[1:]
        key = ".".join(location) or "body"
        message = str(error.get("msg", "Valor invalido"))
        if message.startswith("Value error, "):
            message = message.removeprefix("Value error, ")
        fields[key] = message
    return fields


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def app_error_handler(_: Request, exc: AppError) -> JSONResponse:
        if exc.status_code >= 500:
            logger.error("AppError %s: %s", exc.code, exc.message)
        return _error_response(exc.status_code, exc.message, exc.code, exc.fields)

    @app.exception_handler(RequestValidationError)
    async def request_validation_handler(
        _: Request, exc: RequestValidationError
    ) -> JSONResponse:
        return _error_response(
            422,
            "Datos invalidos",
            "VALIDATION_ERROR",
            _validation_fields(exc),
        )

    @app.exception_handler(IntegrityError)
    async def integrity_error_handler(_: Request, exc: IntegrityError) -> JSONResponse:
        logger.warning("Conflicto de integridad en base de datos: %s", exc)
        return _error_response(
            400,
            "La operacion entra en conflicto con datos existentes",
            "INTEGRITY_ERROR",
        )

    @app.exception_handler(StarletteHTTPException)
    async def http_exception_handler(
        _: Request, exc: StarletteHTTPException
    ) -> JSONResponse:
        detail = exc.detail if isinstance(exc.detail, str) else str(exc.detail)
        return _error_response(exc.status_code, detail, _http_code(exc.status_code))

    @app.exception_handler(Exception)
    async def unhandled_exception_handler(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Error no controlado", exc_info=exc)
        return _error_response(
            500,
            "Error interno del servidor",
            "INTERNAL_ERROR",
        )
