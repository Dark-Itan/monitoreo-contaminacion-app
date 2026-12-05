"""Entidades del dominio de analitica."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID

from src.features.measurements.domain.pollutants import Pollutant, Unit


class Granularity(str, Enum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


@dataclass(frozen=True, slots=True)
class SeriesPoint:
    timestamp: datetime
    value: float
    min: float
    max: float
    avg: float


@dataclass(frozen=True, slots=True)
class PeriodStats:
    date: str
    avg: float | None
    min: float | None
    max: float | None
    count: int


@dataclass(frozen=True, slots=True)
class ComparisonDelta:
    avg: float | None
    min: float | None
    max: float | None
    count: int


@dataclass(frozen=True, slots=True)
class Comparison:
    pollutant: Pollutant
    date1: PeriodStats
    date2: PeriodStats
    delta: ComparisonDelta


@dataclass(frozen=True, slots=True)
class MeasurementRow:
    station_name: str
    station_code: str
    pollutant: Pollutant
    value: float
    unit: Unit
    measured_at: datetime


@dataclass(frozen=True, slots=True)
class ReportSummary:
    count: int
    avg: float | None
    min: float | None
    max: float | None
