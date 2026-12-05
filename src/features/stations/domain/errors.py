"""Errores de negocio del feature stations."""
from __future__ import annotations

from src.core.exceptions import ConflictError, NotFoundError


class StationNotFoundError(NotFoundError):
    code = "STATION_NOT_FOUND"
    default_message = "Estacion no encontrada"


class StationCodeAlreadyExistsError(ConflictError):
    code = "STATION_CODE_ALREADY_EXISTS"
    default_message = "Ya existe una estacion con ese code"


class ZoneNotFoundError(NotFoundError):
    code = "ZONE_NOT_FOUND"
    default_message = "La zona indicada no existe"
