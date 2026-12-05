"""Casos de uso del feature analytics."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import date, datetime, time, timedelta, timezone
from uuid import UUID

from src.core.exceptions import ValidationAppError
from src.features.analytics.domain.entities import (
    Comparison,
    ComparisonDelta,
    Granularity,
    MeasurementRow,
    PeriodStats,
    ReportSummary,
    SeriesPoint,
)
from src.features.analytics.domain.repositories import AnalyticsRepository
from src.features.measurements.domain.pollutants import Pollutant


def _to_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _day_range(day: date) -> tuple[datetime, datetime]:
    start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    return start, start + timedelta(days=1)


def _delta(a: float | None, b: float | None) -> float | None:
    if a is None or b is None:
        return None
    return round(b - a, 6)


@dataclass(frozen=True, slots=True)
class ReportData:
    pollutant: Pollutant
    date_from: datetime | None
    date_to: datetime | None
    summary: ReportSummary
    rows: list[MeasurementRow]


class AnalyticsService:
    def __init__(self, repository: AnalyticsRepository) -> None:
        self._repository = repository

    def series(
        self,
        *,
        station_id: UUID | None,
        pollutant: Pollutant,
        date_from: datetime | None,
        date_to: datetime | None,
        granularity: Granularity,
    ) -> list[SeriesPoint]:
        normalized_from = _to_utc(date_from)
        normalized_to = _to_utc(date_to)
        if (
            normalized_from is not None
            and normalized_to is not None
            and normalized_from > normalized_to
        ):
            raise ValidationAppError(
                "El rango de fechas es invalido",
                fields={"from": "Debe ser menor o igual que 'to'"},
            )
        return self._repository.series(
            station_id=station_id,
            pollutant=pollutant,
            date_from=normalized_from,
            date_to=normalized_to,
            granularity=granularity,
        )

    def compare(
        self,
        *,
        pollutant: Pollutant,
        date1: date,
        date2: date,
    ) -> Comparison:
        start1, end1 = _day_range(date1)
        start2, end2 = _day_range(date2)
        stats1 = self._repository.day_stats(
            pollutant=pollutant, day_start=start1, day_end=end1
        )
        stats2 = self._repository.day_stats(
            pollutant=pollutant, day_start=start2, day_end=end2
        )
        return Comparison(
            pollutant=pollutant,
            date1=stats1,
            date2=stats2,
            delta=ComparisonDelta(
                avg=_delta(stats1.avg, stats2.avg),
                min=_delta(stats1.min, stats2.min),
                max=_delta(stats1.max, stats2.max),
                count=stats2.count - stats1.count,
            ),
        )

    def report_data(
        self,
        *,
        pollutant: Pollutant,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> ReportData:
        normalized_from = _to_utc(date_from)
        normalized_to = _to_utc(date_to)
        if (
            normalized_from is not None
            and normalized_to is not None
            and normalized_from > normalized_to
        ):
            raise ValidationAppError(
                "El rango de fechas es invalido",
                fields={"from": "Debe ser menor o igual que 'to'"},
            )
        rows = self._repository.measurements_for_report(
            pollutant=pollutant,
            date_from=normalized_from,
            date_to=normalized_to,
        )
        values = [row.value for row in rows]
        summary = ReportSummary(
            count=len(values),
            avg=(round(sum(values) / len(values), 6) if values else None),
            min=(round(min(values), 6) if values else None),
            max=(round(max(values), 6) if values else None),
        )
        return ReportData(
            pollutant=pollutant,
            date_from=normalized_from,
            date_to=normalized_to,
            summary=summary,
            rows=rows,
        )
