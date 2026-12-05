"""Errores de negocio del feature geography."""
from __future__ import annotations

from src.core.exceptions import NotFoundError


class GeoPointNotFoundError(NotFoundError):
    code = "GEO_POINT_NOT_FOUND"
    default_message = "Punto geografico no encontrado"
