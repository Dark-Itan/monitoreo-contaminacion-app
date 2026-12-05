"""Schemas Pydantic V2 del feature analytics."""
from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from src.features.measurements.domain.pollutants import Pollutant


class SeriesPointResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    timestamp: datetime
    value: float
    min: float
    max: float
    avg: float


class SeriesResponse(BaseModel):
    points: list[SeriesPointResponse]


class PeriodStatsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    date: str
    avg: float | None
    min: float | None
    max: float | None
    count: int


class ComparisonDeltaResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    avg: float | None
    min: float | None
    max: float | None
    count: int


class ComparisonResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    pollutant: Pollutant
    date1: PeriodStatsResponse
    date2: PeriodStatsResponse
    delta: ComparisonDeltaResponse
