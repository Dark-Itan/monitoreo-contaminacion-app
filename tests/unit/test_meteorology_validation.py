"""Tests de validaciones criticas del feature meteorology."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from uuid import UUID

import pytest
from pydantic import ValidationError

from src.features.meteorology.application.schemas import MeteoCreate
from src.features.meteorology.application.services import MeteoService
from src.features.meteorology.domain.entities import StationRef
from src.features.meteorology.domain.errors import (
    StationInactiveError,
    StationNotFoundError,
)

STATION_ID = UUID("11111111-1111-1111-1111-111111111111")


def payload(**overrides: object) -> dict[str, object]:
    base: dict[str, object] = {
        "station_id": STATION_ID,
        "temperature_c": 22.5,
        "wind_speed_ms": 3.1,
        "wind_direction_deg": 180,
        "recorded_at": datetime.now(timezone.utc) - timedelta(hours=1),
    }
    base.update(overrides)
    return base


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("temperature_c", -50),
        ("temperature_c", 60),
        ("wind_speed_ms", 0),
        ("wind_speed_ms", 100),
        ("wind_direction_deg", 0),
        ("wind_direction_deg", 359.99),
    ],
)
def test_meteorology_accepts_contract_limits(field: str, value: float) -> None:
    record = MeteoCreate(**payload(**{field: value}))
    assert getattr(record, field) == value


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("temperature_c", -50.01),
        ("temperature_c", 60.01),
        ("wind_speed_ms", -0.01),
        ("wind_speed_ms", 100.01),
        ("wind_direction_deg", -0.01),
        ("wind_direction_deg", 360),
        ("wind_direction_deg", 720),
        ("temperature_c", "no-es-numero"),
    ],
)
def test_meteorology_rejects_out_of_range(field: str, value: object) -> None:
    with pytest.raises(ValidationError):
        MeteoCreate(**payload(**{field: value}))


def test_naive_recorded_at_is_assumed_utc() -> None:
    record = MeteoCreate(**payload(recorded_at=datetime(2020, 1, 1, 12)))
    assert record.recorded_at.tzinfo == timezone.utc


class FakeStationLookup:
    def __init__(self, station: StationRef | None) -> None:
        self._station = station

    def find_by_id(self, station_id: UUID) -> StationRef | None:
        if self._station is None or self._station.id != station_id:
            return None
        return self._station


class FakeMeteoRepository:
    def __init__(self) -> None:
        self.added: list[object] = []

    def add(self, record: object) -> object:
        self.added.append(record)
        return record


def test_inactive_station_cannot_receive_meteorology() -> None:
    service = MeteoService(
        FakeMeteoRepository(),  # type: ignore[arg-type]
        FakeStationLookup(
            StationRef(id=STATION_ID, code="ST002", is_active=False)
        ),
    )
    with pytest.raises(StationInactiveError) as exc_info:
        service.create(MeteoCreate(**payload()))
    assert exc_info.value.status_code == 400
    assert exc_info.value.code == "STATION_INACTIVE"


def test_missing_station_is_reported_as_404() -> None:
    service = MeteoService(
        FakeMeteoRepository(),  # type: ignore[arg-type]
        FakeStationLookup(None),
    )
    with pytest.raises(StationNotFoundError) as exc_info:
        service.create(MeteoCreate(**payload()))
    assert exc_info.value.status_code == 404
    assert exc_info.value.code == "STATION_NOT_FOUND"


def test_active_station_creates_record() -> None:
    repository = FakeMeteoRepository()
    service = MeteoService(
        repository,  # type: ignore[arg-type]
        FakeStationLookup(
            StationRef(id=STATION_ID, code="ST002", is_active=True)
        ),
    )
    record = service.create(MeteoCreate(**payload()))
    assert record.station_id == STATION_ID
    assert repository.added == [record]
