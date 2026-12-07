"""Schemas Pydantic V2 del feature maps."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict

from pydantic import Field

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


class HeatmapExportRequest(BaseModel):
    image_base64: str = Field(
        ...,
        min_length=1,
        description="Captura del mapa en base64 (data URL PNG o base64 puro)",
    )
    pollutant: Pollutant
    date: str = Field(..., description="Fecha YYYY-MM-DD")
    method: InterpolationMethod = InterpolationMethod.IDW
    resolution: int = Field(50, ge=2, le=200)
    hour: int | None = Field(None, ge=0, le=23, description="Hora UTC (0-23)")
