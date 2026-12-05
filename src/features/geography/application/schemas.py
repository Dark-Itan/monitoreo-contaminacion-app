"""Schemas Pydantic V2 del feature geography."""
from __future__ import annotations

import math
from datetime import datetime
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationError,
    field_validator,
    model_validator,
)

from src.core.exceptions import ValidationAppError


def _validate_name(value: str) -> str:
    value = value.strip()
    if not value:
        raise ValueError("El nombre no puede estar vacio")
    return value


class GeoPointCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    elevation_m: float = Field(ge=-500, le=9000, allow_inf_nan=False)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _validate_name(value)


class GeoPointUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    lat: float | None = Field(default=None, ge=-90, le=90, allow_inf_nan=False)
    lon: float | None = Field(default=None, ge=-180, le=180, allow_inf_nan=False)
    elevation_m: float | None = Field(
        default=None, ge=-500, le=9000, allow_inf_nan=False
    )

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        return _validate_name(value) if value is not None else value

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "GeoPointUpdate":
        values = (self.name, self.lat, self.lon, self.elevation_m)
        if all(value is None for value in values):
            raise ValueError("Debe enviar al menos un campo para actualizar")
        return self


class GeoPointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    lat: float
    lon: float
    elevation_m: float
    created_at: datetime


class GeoPolygonCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    coordinates: list[list[float]] = Field(min_length=3)

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _validate_name(value)

    @field_validator("coordinates")
    @classmethod
    def validate_coordinates(
        cls, coordinates: list[list[float]]
    ) -> list[list[float]]:
        for index, pair in enumerate(coordinates):
            if len(pair) != 2:
                raise ValueError(
                    f"El vertice {index} debe tener exactamente [lon, lat]"
                )
            lon, lat = pair
            if not (math.isfinite(lon) and math.isfinite(lat)):
                raise ValueError(f"El vertice {index} contiene valores no finitos")
            if not -180 <= lon <= 180:
                raise ValueError(f"El vertice {index} tiene longitud fuera de [-180, 180]")
            if not -90 <= lat <= 90:
                raise ValueError(f"El vertice {index} tiene latitud fuera de [-90, 90]")

        first, last = coordinates[0], coordinates[-1]
        if abs(first[0] - last[0]) > 1e-9 or abs(first[1] - last[1]) > 1e-9:
            raise ValueError(
                "El primer punto debe ser igual al ultimo (poligono cerrado)"
            )

        distinct = {
            (round(pair[0], 9), round(pair[1], 9))
            for pair in coordinates[:-1]
        }
        if len(distinct) < 3:
            raise ValueError(
                "El poligono debe tener al menos 3 vertices distintos ademas del cierre"
            )
        return coordinates


class GeoPolygonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    coordinates: list[list[float]]
    created_at: datetime


class ImportRowError(BaseModel):
    row: int
    reason: str


class ImportResult(BaseModel):
    inserted: int
    errors: list[ImportRowError]


class BBox(BaseModel):
    min_lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    min_lat: float = Field(ge=-90, le=90, allow_inf_nan=False)
    max_lon: float = Field(ge=-180, le=180, allow_inf_nan=False)
    max_lat: float = Field(ge=-90, le=90, allow_inf_nan=False)

    @model_validator(mode="after")
    def validate_order(self) -> "BBox":
        if self.min_lon >= self.max_lon:
            raise ValueError("min_lon debe ser menor que max_lon")
        if self.min_lat >= self.max_lat:
            raise ValueError("min_lat debe ser menor que max_lat")
        return self


def parse_bbox(raw: str) -> BBox:
    """Parsea 'lon1,lat1,lon2,lat2' y valida el contrato."""
    parts = [part.strip() for part in raw.split(",")]
    if len(parts) != 4:
        raise ValidationAppError(
            "El parametro bbox debe tener el formato lon1,lat1,lon2,lat2",
            fields={"bbox": "Se esperaban 4 valores separados por coma"},
        )
    try:
        min_lon, min_lat, max_lon, max_lat = (float(part) for part in parts)
    except ValueError as exc:
        raise ValidationAppError(
            "El parametro bbox contiene valores no numericos",
            fields={"bbox": "Todos los valores deben ser numericos"},
        ) from exc

    try:
        return BBox(
            min_lon=min_lon,
            min_lat=min_lat,
            max_lon=max_lon,
            max_lat=max_lat,
        )
    except ValidationError as exc:
        fields = {
            ".".join(str(part) for part in error["loc"]): error["msg"]
            for error in exc.errors()
        }
        raise ValidationAppError(
            "El parametro bbox es invalido",
            fields=fields or {"bbox": "Valores fuera de rango"},
        ) from exc


class ElevationBounds(BaseModel):
    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float


class ElevationGridResponse(BaseModel):
    grid: list[list[float]]
    bounds: ElevationBounds
