"""Schemas Pydantic V2 del feature maps."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from src.features.maps.domain.entities import InterpolationMethod
from src.features.measurements.domain.pollutants import Pollutant


class HeatmapBounds(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float


class HeatmapStation(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    lat: float
    lon: float
    value: float


class HeatmapResponse(BaseModel):
    pollutant: Pollutant
    method: InterpolationMethod
    bounds: HeatmapBounds
    grid: list[list[float]]
    resolution: int
    stations: list[HeatmapStation]
    is_interpolated: bool
    generated_at: datetime


class CriticalZoneResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    centroid_lat: float
    centroid_lon: float
    max_value: float
    cell_count: int


class CriticalZonesResponse(BaseModel):
    zones: list[CriticalZoneResponse]
