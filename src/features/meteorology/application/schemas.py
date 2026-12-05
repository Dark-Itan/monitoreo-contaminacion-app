"""Schemas Pydantic V2 del feature meteorology."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from pydantic import BaseModel, ConfigDict, field_validator

from src.core.validation import TemperatureC, WindDirectionDeg, WindSpeedMs


def _normalize_recorded_at(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class MeteoCreate(BaseModel):
    station_id: UUID
    temperature_c: TemperatureC
    wind_speed_ms: WindSpeedMs
    wind_direction_deg: WindDirectionDeg
    recorded_at: datetime

    @field_validator("recorded_at")
    @classmethod
    def validate_recorded_at(cls, value: datetime) -> datetime:
        return _normalize_recorded_at(value)


class MeteoResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    station_id: UUID
    temperature_c: float
    wind_speed_ms: float
    wind_direction_deg: float
    recorded_at: datetime
    created_at: datetime
