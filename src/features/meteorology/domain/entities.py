"""Entidades del dominio de meteorologia."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class MeteoRecord:
    id: UUID
    station_id: UUID
    temperature_c: float
    wind_speed_ms: float
    wind_direction_deg: float
    recorded_at: datetime
    created_at: datetime


@dataclass(frozen=True, slots=True)
class StationRef:
    """Vista minima de una estacion para validar registros meteorologicos."""

    id: UUID
    code: str
    is_active: bool
