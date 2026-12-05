"""Tests unitarios del IDW y de las zonas criticas (numpy puro)."""
from __future__ import annotations

import numpy as np
import pytest

from src.features.maps.domain.critical_zones import find_critical_zones
from src.features.maps.domain.idw import (
    GeoBounds,
    compute_bounds,
    idw_grid,
)


def test_distance_zero_uses_real_station_value() -> None:
    """Una celda que coincide con una estacion no divide por cero."""
    bounds = GeoBounds(min_lat=0.0, max_lat=1.0, min_lon=0.0, max_lon=1.0)
    # Resolucion 5 -> ejes [0, 0.25, 0.5, 0.75, 1].
    grid = idw_grid(
        station_lats=[0.25, 0.75],
        station_lons=[0.25, 0.75],
        values=[10.0, 20.0],
        bounds=bounds,
        resolution=5,
    )

    assert np.all(np.isfinite(grid))
    assert grid[1, 1] == pytest.approx(10.0)
    assert grid[3, 3] == pytest.approx(20.0)
    # Las esquinas quedan dominadas por la estacion mas cercana.
    assert grid[0, 0] < grid[4, 4]


def test_single_station_interpolates_constant_value() -> None:
    bounds = GeoBounds(min_lat=10.0, max_lat=20.0, min_lon=-80.0, max_lon=-70.0)
    grid = idw_grid(
        station_lats=[15.0],
        station_lons=[-75.0],
        values=[42.5],
        bounds=bounds,
        resolution=7,
    )

    assert grid.shape == (7, 7)
    assert np.allclose(grid, 42.5)


def test_grid_is_deterministic() -> None:
    bounds = GeoBounds(min_lat=4.5, max_lat=4.9, min_lon=-74.2, max_lon=-73.8)
    lats = [4.55, 4.70, 4.85]
    lons = [-74.10, -74.00, -73.90]
    values = [12.0, 30.0, 18.0]

    first = idw_grid(lats, lons, values, bounds, resolution=13)
    second = idw_grid(lats, lons, values, bounds, resolution=13)

    np.testing.assert_array_equal(first, second)
    assert first.shape == (13, 13)


def test_grid_weights_nearer_station_more() -> None:
    bounds = GeoBounds(min_lat=0.0, max_lat=1.0, min_lon=0.0, max_lon=1.0)
    grid = idw_grid(
        station_lats=[0.1, 0.9],
        station_lons=[0.1, 0.9],
        values=[0.0, 100.0],
        bounds=bounds,
        resolution=11,
    )

    assert grid[1, 1] < 50.0
    assert grid[9, 9] > 50.0


def test_compute_bounds_adds_padding_for_single_station() -> None:
    bounds = compute_bounds([4.65], [-74.05])

    assert bounds.min_lat < 4.65 < bounds.max_lat
    assert bounds.min_lon < -74.05 < bounds.max_lon


def test_idw_rejects_empty_stations() -> None:
    bounds = GeoBounds(min_lat=0.0, max_lat=1.0, min_lon=0.0, max_lon=1.0)
    with pytest.raises(ValueError):
        idw_grid([], [], [], bounds, resolution=5)


def test_critical_zones_finds_connected_component_centroid() -> None:
    grid = np.array(
        [
            [0.0, 10.0, 0.0],
            [0.0, 12.0, 0.0],
            [0.0, 0.0, 0.0],
        ]
    )
    bounds = GeoBounds(min_lat=0.0, max_lat=2.0, min_lon=0.0, max_lon=2.0)

    zones = find_critical_zones(grid, bounds, threshold=5.0)

    assert len(zones) == 1
    zone = zones[0]
    assert zone.cell_count == 2
    assert zone.max_value == 12.0
    assert zone.centroid_lat == pytest.approx(0.5)
    assert zone.centroid_lon == pytest.approx(1.0)


def test_critical_zones_returns_empty_when_threshold_not_exceeded() -> None:
    grid = np.array([[1.0, 2.0], [3.0, 4.0]])
    bounds = GeoBounds(min_lat=0.0, max_lat=1.0, min_lon=0.0, max_lon=1.0)

    assert find_critical_zones(grid, bounds, threshold=100.0) == []
