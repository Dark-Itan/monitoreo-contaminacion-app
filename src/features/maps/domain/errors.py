"""Errores de negocio del feature maps."""
from __future__ import annotations

from src.core.exceptions import BadRequestError, NotFoundError


class MapDataNotFoundError(NotFoundError):
    code = "NO_MEASUREMENTS_FOUND"
    default_message = (
        "No hay mediciones para el contaminante y la fecha indicados"
    )


class UnsupportedInterpolationMethodError(BadRequestError):
    code = "UNSUPPORTED_INTERPOLATION_METHOD"
    default_message = "Solo esta implementado el metodo IDW"
