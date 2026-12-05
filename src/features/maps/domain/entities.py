"""Entidades y enums del dominio de mapas."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID

from src.features.maps.domain.idw import GeoBounds
from src.features.measurements.domain.pollutants import Pollutant


class InterpolationMethod(str, Enum):
    IDW = "IDW"
    KRIGING = "KRIGING"


@dataclass(frozen=True, slots=True)
class StationSample:
    """Valor real de una estacion para el contaminante y fecha consultados."""

    id: UUID
    name: str
    lat: float
    lon: float
    value: float


@dataclass(frozen=True, slots=True)
class Heatmap:
    pollutant: Pollutant
    method: InterpolationMethod
    bounds: GeoBounds
    grid: list[list[float]]
    resolution: int
    stations: list[StationSample]
    is_interpolated: bool
    generated_at: datetime


@dataclass(frozen=True, slots=True)
class CriticalZone:
    centroid_lat: float
    centroid_lon: float
    max_value: float
    cell_count: int
