"""Schemas Pydantic V2 del feature stations."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator

from src.core.validation import ElevationMeters, Latitude, Longitude


def _validate_name(value: str) -> str:
    value = value.strip()
    if len(value) < 3:
        raise ValueError("El nombre debe tener al menos 3 caracteres")
    return value


def _validate_code(value: str) -> str:
    return value.strip().upper()


def _validate_description(value: str) -> str:
    return value.strip()


class StationCreate(BaseModel):
    name: str = Field(min_length=3, max_length=100)
    code: str = Field(min_length=3, max_length=20, pattern=r"^[A-Za-z0-9]+$")
    description: str = Field(max_length=500)
    lat: Latitude
    lon: Longitude
    elevation_m: ElevationMeters
    zone_id: UUID | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _validate_name(value)

    @field_validator("code")
    @classmethod
    def validate_code(cls, value: str) -> str:
        return _validate_code(value)

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str) -> str:
        return _validate_description(value)


class StationUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=3, max_length=100)
    description: str | None = Field(default=None, max_length=500)
    is_active: bool | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        return _validate_name(value) if value is not None else value

    @field_validator("description")
    @classmethod
    def validate_description(cls, value: str | None) -> str | None:
        return _validate_description(value) if value is not None else value

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "StationUpdate":
        if self.name is None and self.description is None and self.is_active is None:
            raise ValueError("Debe enviar al menos un campo para actualizar")
        return self


class StationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    name: str
    code: str
    description: str
    lat: float
    lon: float
    elevation_m: float
    is_active: bool
    zone_id: UUID | None
    created_at: datetime


class StationToggleResponse(BaseModel):
    id: UUID
    is_active: bool
