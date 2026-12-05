"""Tests unitarios del servicio de analitica (sin BD)."""
from __future__ import annotations

from datetime import date, datetime, timezone
from uuid import UUID

import pytest

from src.core.exceptions import ValidationAppError
from src.features.analytics.application.services import AnalyticsService
from src.features.analytics.domain.entities import (
    Granularity,
    MeasurementRow,
    PeriodStats,
    SeriesPoint,
)
from src.features.measurements.domain.pollutants import Pollutant, Unit


class FakeAnalyticsRepository:
    def __init__(self) -> None:
        self.series_result: list[SeriesPoint] = []
        self.day_stats_by_date: dict[str, PeriodStats] = {}
        self.rows: list[MeasurementRow] = []

    def series(self, **kwargs):  # type: ignore[no-untyped-def]
        self.last_series_kwargs = kwargs
        return self.series_result

    def day_stats(self, *, pollutant, day_start, day_end):  # type: ignore[no-untyped-def]
        key = day_start.date().isoformat()
        return self.day_stats_by_date.get(
            key,
            PeriodStats(date=key, avg=None, min=None, max=None, count=0),
        )

    def measurements_for_report(self, **kwargs):  # type: ignore[no-untyped-def]
        return self.rows


def test_series_returns_empty_list_when_no_data() -> None:
    service = AnalyticsService(FakeAnalyticsRepository())
    result = service.series(
        station_id=None,
        pollutant=Pollutant.PM25,
        date_from=None,
        date_to=None,
        granularity=Granularity.DAY,
    )
    assert result == []


def test_series_rejects_invalid_date_range() -> None:
    service = AnalyticsService(FakeAnalyticsRepository())
    with pytest.raises(ValidationAppError):
        service.series(
            station_id=None,
            pollutant=Pollutant.PM25,
            date_from=datetime(2026, 1, 2, tzinfo=timezone.utc),
            date_to=datetime(2026, 1, 1, tzinfo=timezone.utc),
            granularity=Granularity.DAY,
        )


def test_compare_computes_delta() -> None:
    repo = FakeAnalyticsRepository()
    repo.day_stats_by_date = {
        "2026-01-01": PeriodStats(
            date="2026-01-01", avg=10.0, min=5.0, max=20.0, count=2
        ),
        "2026-01-02": PeriodStats(
            date="2026-01-02", avg=15.0, min=8.0, max=30.0, count=3
        ),
    }
    service = AnalyticsService(repo)

    result = service.compare(
        pollutant=Pollutant.PM25,
        date1=date(2026, 1, 1),
        date2=date(2026, 1, 2),
    )

    assert result.delta.avg == 5.0
    assert result.delta.min == 3.0
    assert result.delta.max == 10.0
    assert result.delta.count == 1


def test_compare_handles_missing_days() -> None:
    service = AnalyticsService(FakeAnalyticsRepository())
    result = service.compare(
        pollutant=Pollutant.PM25,
        date1=date(2026, 1, 1),
        date2=date(2026, 1, 2),
    )
    assert result.date1.count == 0
    assert result.date2.avg is None
    assert result.delta.avg is None
    assert result.delta.count == 0


def test_report_data_summarizes_rows() -> None:
    repo = FakeAnalyticsRepository()
    repo.rows = [
        MeasurementRow(
            station_name="Estacion Norte",
            station_code="ST002",
            pollutant=Pollutant.PM25,
            value=10.0,
            unit=Unit.MICROGRAMS_PER_CUBIC_METER,
            measured_at=datetime(2026, 1, 1, tzinfo=timezone.utc),
        ),
        MeasurementRow(
            station_name="Estacion Norte",
            station_code="ST002",
            pollutant=Pollutant.PM25,
            value=20.0,
            unit=Unit.MICROGRAMS_PER_CUBIC_METER,
            measured_at=datetime(2026, 1, 2, tzinfo=timezone.utc),
        ),
    ]
    service = AnalyticsService(repo)

    report = service.report_data(
        pollutant=Pollutant.PM25,
        date_from=None,
        date_to=None,
    )

    assert report.summary.count == 2
    assert report.summary.avg == 15.0
    assert report.summary.min == 10.0
    assert report.summary.max == 20.0
