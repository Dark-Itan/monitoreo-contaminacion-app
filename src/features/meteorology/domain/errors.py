"""Errores de negocio del feature meteorology."""
from __future__ import annotations

from src.core.exceptions import BadRequestError, NotFoundError


class StationNotFoundError(NotFoundError):
    code = "STATION_NOT_FOUND"
    default_message = "La estacion indicada no existe"


class StationInactiveError(BadRequestError):
    code = "STATION_INACTIVE"
    default_message = "La estacion esta inactiva y no puede recibir meteorologia"
