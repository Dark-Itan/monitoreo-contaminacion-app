"""Entidades del dominio de mediciones."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID

from src.features.measurements.domain.pollutants import Pollutant, Unit


@dataclass(frozen=True, slots=True)
class Measurement:
    id: UUID
    station_id: UUID
    pollutant: Pollutant
    value: float
    unit: Unit
    measured_at: datetime
    created_at: datetime


@dataclass(frozen=True, slots=True)
class StationRef:
    """Vista minima de una estacion para validar mediciones."""

    id: UUID
    code: str
    is_active: bool
