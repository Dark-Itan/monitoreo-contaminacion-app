"""Tests de validaciones criticas del feature measurements."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import UUID, uuid4

import pytest
from pydantic import ValidationError

from src.features.measurements.application.csv_import import parse_measurement_csv
from src.features.measurements.application.schemas import (
    MeasurementCreate,
    MeasurementUpdate,
)
from src.features.measurements.application.services import MeasurementService
from src.features.measurements.domain.entities import StationRef
from src.features.measurements.domain.errors import StationInactiveError
from src.features.measurements.domain.pollutants import Pollutant, Unit

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
STATION_ID = UUID("11111111-1111-1111-1111-111111111111")
YESTERDAY = datetime.now(timezone.utc) - timedelta(days=1)


def payload(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "station_id": STATION_ID,
        "pollutant": Pollutant.PM25,
        "value": 35.2,
        "unit": Unit.MICROGRAMS_PER_CUBIC_METER,
        "measured_at": YESTERDAY,
    }
    base.update(overrides)
    return base


@pytest.mark.parametrize(
    ("pollutant", "value", "unit"),
    [
        (Pollutant.PM25, 35.2, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.PM10, 0, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.NO2, 2000, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.SO2, 10, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.O3, 15, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.CO, 100, Unit.PPM),
    ],
)
def test_valid_measurements_by_pollutant(
    pollutant: Pollutant, value: float, unit: Unit
) -> None:
    measurement = MeasurementCreate(
        **payload(pollutant=pollutant, value=value, unit=unit)
    )
    assert measurement.pollutant is pollutant
    assert measurement.unit is unit


@pytest.mark.parametrize(
    ("pollutant", "value", "unit"),
    [
        (Pollutant.PM25, 10, Unit.PPM),
        (Pollutant.CO, 10, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.PM25, 2000.01, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.PM10, 9999, Unit.MICROGRAMS_PER_CUBIC_METER),
        (Pollutant.CO, 100.01, Unit.PPM),
        (Pollutant.NO2, -0.01, Unit.MICROGRAMS_PER_CUBIC_METER),
    ],
)
def test_invalid_unit_or_range_is_rejected(
    pollutant: Pollutant, value: float, unit: Unit
) -> None:
    with pytest.raises(ValidationError):
        MeasurementCreate(**payload(pollutant=pollutant, value=value, unit=unit))


def test_value_must_be_numeric() -> None:
    with pytest.raises(ValidationError):
        MeasurementCreate(**payload(value="no-numero"))


def test_future_measured_at_is_rejected() -> None:
    with pytest.raises(ValidationError):
        MeasurementCreate(
            **payload(measured_at=datetime.now(timezone.utc) + timedelta(days=1))
        )


def test_naive_measured_at_is_assumed_utc() -> None:
    measurement = MeasurementCreate(**payload(measured_at=datetime(2020, 1, 1, 12)))
    assert measurement.measured_at.tzinfo == timezone.utc


def test_invalid_pollutant_is_rejected() -> None:
    with pytest.raises(ValidationError):
        MeasurementCreate(**payload(pollutant="PM2.5"))


def test_update_requires_at_least_one_field() -> None:
    with pytest.raises(ValidationError):
        MeasurementUpdate()


def test_update_rejects_future_date() -> None:
    with pytest.raises(ValidationError):
        MeasurementUpdate(
            measured_at=datetime.now(timezone.utc) + timedelta(days=1)
        )


class FakeStationLookup:
    def __init__(self, stations: dict[str, StationRef]) -> None:
        self._stations = stations

    def find_by_id(self, station_id: UUID) -> StationRef | None:
        return next(
            (
                station
                for station in self._stations.values()
                if station.id == station_id
            ),
            None,
        )

    def find_by_code(self, code: str) -> StationRef | None:
        return self._stations.get(code.upper())


class FakeMeasurementRepository:
    def __init__(self) -> None:
        self.added: list[object] = []

    def add(self, measurement: object) -> object:
        self.added.append(measurement)
        return measurement


def test_inactive_station_cannot_receive_measurements() -> None:
    lookup = FakeStationLookup(
        {
            "ST002": StationRef(
                id=STATION_ID,
                code="ST002",
                is_active=False,
            )
        }
    )
    service = MeasurementService(FakeMeasurementRepository(), lookup)  # type: ignore[arg-type]
    with pytest.raises(StationInactiveError) as exc_info:
        service.create(MeasurementCreate(**payload()))
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "STATION_INACTIVE"


def test_csv_import_keeps_valid_rows_and_reports_errors() -> None:
    lookup = FakeStationLookup(
        {
            "ST002": StationRef(
                id=STATION_ID,
                code="ST002",
                is_active=True,
            )
        }
    )
    content = (FIXTURES / "measurements_import.csv").read_bytes()
    valid_rows, errors = parse_measurement_csv(content, lookup)

    assert len(valid_rows) == 2
    assert {row.pollutant for row in valid_rows} == {
        Pollutant.PM25,
        Pollutant.CO,
    }
    assert len(errors) == 7
    assert {error.row for error in errors} == {4, 5, 6, 7, 8, 9, 10}
