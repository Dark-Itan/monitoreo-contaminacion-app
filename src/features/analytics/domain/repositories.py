"""Puertos de salida del feature analytics."""
from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from src.features.analytics.domain.entities import (
    Granularity,
    MeasurementRow,
    PeriodStats,
    SeriesPoint,
)
from src.features.measurements.domain.pollutants import Pollutant


class AnalyticsRepository(Protocol):
    def series(
        self,
        *,
        station_id: UUID | None,
        pollutant: Pollutant,
        date_from: datetime | None,
        date_to: datetime | None,
        granularity: Granularity,
    ) -> list[SeriesPoint]: ...

    def day_stats(
        self,
        *,
        pollutant: Pollutant,
        day_start: datetime,
        day_end: datetime,
    ) -> PeriodStats: ...

    def measurements_for_report(
        self,
        *,
        pollutant: Pollutant,
        date_from: datetime | None,
        date_to: datetime | None,
        limit: int = 500,
    ) -> list[MeasurementRow]: ...
