"""Tests de validaciones criticas del feature geography."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from pydantic import ValidationError

from src.core.exceptions import ValidationAppError
from src.features.geography.application.csv_import import parse_geo_points_csv
from src.features.geography.application.schemas import (
    BBox,
    GeoPointCreate,
    GeoPolygonCreate,
    parse_bbox,
)
from src.features.geography.domain.elevation import simulate_elevation_grid

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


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
def test_geo_point_rejects_out_of_range_values(field: str, value: float) -> None:
    payload = {"name": "Punto", "lat": 4.6, "lon": -74.1, "elevation_m": 2500.0}
    payload[field] = value
    with pytest.raises(ValidationError):
        GeoPointCreate(**payload)


def test_geo_point_rejects_text_latitude() -> None:
    with pytest.raises(ValidationError):
        GeoPointCreate(
            name="Punto",
            lat="no-es-un-numero",
            lon=-74.1,
            elevation_m=2500.0,
        )


def test_polygon_requires_closure() -> None:
    with pytest.raises(ValidationError):
        GeoPolygonCreate(
            name="Zona",
            coordinates=[
                [-74.10, 4.60],
                [-74.00, 4.60],
                [-74.05, 4.70],
            ],
        )


def test_polygon_requires_three_distinct_vertices() -> None:
    with pytest.raises(ValidationError):
        GeoPolygonCreate(
            name="Zona degenerada",
            coordinates=[
                [-74.10, 4.60],
                [-74.00, 4.60],
                [-74.10, 4.60],
            ],
        )


def test_valid_closed_polygon() -> None:
    polygon = GeoPolygonCreate(
        name="Zona",
        coordinates=[
            [-74.10, 4.60],
            [-74.00, 4.60],
            [-74.05, 4.70],
            [-74.10, 4.60],
        ],
    )
    assert polygon.coordinates[0] == polygon.coordinates[-1]
    assert len(polygon.coordinates) == 4


def test_elevation_grid_is_deterministic_and_has_expected_shape() -> None:
    first = simulate_elevation_grid(4.5, 4.8, -74.2, -74.0, 50)
    second = simulate_elevation_grid(4.5, 4.8, -74.2, -74.0, 50)
    assert first.shape == (50, 50)
    assert np.array_equal(first, second)
    assert float(first.min()) >= -500.0
    assert float(first.max()) <= 9000.0
    assert simulate_elevation_grid(4.5, 4.8, -74.2, -74.0, 10).shape == (10, 10)


def test_parse_bbox_valid() -> None:
    bbox = parse_bbox("-74.2,4.5,-74.0,4.8")
    assert isinstance(bbox, BBox)
    assert (bbox.min_lon, bbox.min_lat) == (-74.2, 4.5)
    assert (bbox.max_lon, bbox.max_lat) == (-74.0, 4.8)


@pytest.mark.parametrize(
    "raw",
    ["1,2,3", "a,b,c,d", "-74.0,4.8,-74.2,4.5", "200,4.5,-74.0,4.8"],
)
def test_parse_bbox_rejects_invalid_input(raw: str) -> None:
    with pytest.raises(ValidationAppError):
        parse_bbox(raw)


def test_csv_import_keeps_valid_rows_and_reports_errors() -> None:
    content = (FIXTURES / "geo_points_import.csv").read_bytes()
    valid_rows, errors = parse_geo_points_csv(content)
    assert len(valid_rows) == 2
    assert {row.name for row in valid_rows} == {"Cerro Norte", "Parque Central"}
    assert len(errors) == 5
    assert {error.row for error in errors} == {4, 5, 6, 7, 8}
