"""Tests de validaciones criticas del feature stations."""
from __future__ import annotations

import pytest
from pydantic import ValidationError

from src.features.stations.application.schemas import StationCreate, StationUpdate

VALID_STATION = {
    "name": "Estacion Centro",
    "code": "EST-001",
    "description": "Estacion de prueba",
    "lat": 4.65,
    "lon": -74.05,
    "elevation_m": 2550.0,
}


def test_station_code_is_normalized_to_uppercase() -> None:
    payload = {**VALID_STATION, "code": "abc123"}
    station = StationCreate(**payload)
    assert station.code == "ABC123"


@pytest.mark.parametrize("name", ["AB", "x" * 101])
def test_station_rejects_invalid_name_length(name: str) -> None:
    with pytest.raises(ValidationError):
        StationCreate(**{**VALID_STATION, "name": name})


@pytest.mark.parametrize("code", ["AB", "X" * 21, "EST-001", "EST 001", "EST_001"])
def test_station_rejects_invalid_code(code: str) -> None:
    with pytest.raises(ValidationError):
        StationCreate(**{**VALID_STATION, "code": code})


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("lat", -90.01),
        ("lat", 90.01),
        ("lon", -180.01),
        ("lon", 180.01),
        ("elevation_m", -500.01),
        ("elevation_m", 9000.01),
    ],
)
def test_station_reuses_geo_ranges(field: str, value: float) -> None:
    with pytest.raises(ValidationError):
        StationCreate(**{**VALID_STATION, field: value})


def test_station_rejects_text_latitude() -> None:
    with pytest.raises(ValidationError):
        StationCreate(**{**VALID_STATION, "lat": "no-es-un-numero"})


def test_station_update_requires_at_least_one_field() -> None:
    with pytest.raises(ValidationError):
        StationUpdate()


def test_station_update_accepts_partial_fields() -> None:
    update = StationUpdate(is_active=False)
    assert update.is_active is False
    assert update.name is None
