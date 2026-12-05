"""Schemas Pydantic V2 del feature measurements."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    ValidationInfo,
    field_validator,
    model_validator,
)

from src.features.measurements.domain.pollutants import (
    Pollutant,
    Unit,
    validate_unit,
    validate_value,
)


def _normalize_measured_at(value: datetime) -> datetime:
    if value.tzinfo is None:
        value = value.replace(tzinfo=timezone.utc)
    value = value.astimezone(timezone.utc)
    if value > datetime.now(timezone.utc):
        raise ValueError("measured_at no puede ser una fecha futura")
    return value


class MeasurementCreate(BaseModel):
    station_id: UUID
    pollutant: Pollutant
    unit: Unit
    value: float = Field(ge=0, allow_inf_nan=False)
    measured_at: datetime

    @field_validator("unit")
    @classmethod
    def validate_unit_for_pollutant(
        cls, value: Unit, info: ValidationInfo
    ) -> Unit:
        pollutant = info.data.get("pollutant")
        if isinstance(pollutant, Pollutant):
            error = validate_unit(pollutant, value)
            if error:
                raise ValueError(error)
        return value

    @field_validator("value")
    @classmethod
    def validate_value_for_pollutant(
        cls, value: float, info: ValidationInfo
    ) -> float:
        pollutant = info.data.get("pollutant")
        if isinstance(pollutant, Pollutant):
            error = validate_value(pollutant, value)
            if error:
                raise ValueError(error)
        return value

    @field_validator("measured_at")
    @classmethod
    def validate_measured_at(cls, value: datetime) -> datetime:
        return _normalize_measured_at(value)


class MeasurementUpdate(BaseModel):
    value: float | None = Field(default=None, ge=0, allow_inf_nan=False)
    unit: Unit | None = None
    measured_at: datetime | None = None

    @field_validator("measured_at")
    @classmethod
    def validate_measured_at(cls, value: datetime | None) -> datetime | None:
        return _normalize_measured_at(value) if value is not None else value

    @model_validator(mode="after")
    def require_at_least_one_field(self) -> "MeasurementUpdate":
        if self.value is None and self.unit is None and self.measured_at is None:
            raise ValueError("Debe enviar al menos un campo para actualizar")
        return self


class MeasurementResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    station_id: UUID
    pollutant: Pollutant
    value: float
    unit: Unit
    measured_at: datetime
    created_at: datetime


class MeasurementPage(BaseModel):
    items: list[MeasurementResponse]
    total: int
    page: int
    size: int
