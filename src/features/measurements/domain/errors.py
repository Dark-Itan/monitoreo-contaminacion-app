"""Errores de negocio del feature measurements."""
from __future__ import annotations

from src.core.exceptions import (
    BadRequestError,
    NotFoundError,
    ValidationAppError,
)


class MeasurementNotFoundError(NotFoundError):
    code = "MEASUREMENT_NOT_FOUND"
    default_message = "Medicion no encontrada"


class StationNotFoundError(NotFoundError):
    code = "STATION_NOT_FOUND"
    default_message = "La estacion indicada no existe"


class StationInactiveError(BadRequestError):
    code = "STATION_INACTIVE"
    default_message = "La estacion esta inactiva y no puede recibir mediciones"


class InvalidMeasurementError(ValidationAppError):
    code = "INVALID_MEASUREMENT"
    default_message = "La medicion no cumple las reglas del contaminante"
