"""Interpolación Kriging (Ordinary Kriging) usando PyKrige.

Misma entrada/salida conceptual que IDW:
- entrada: lat/lon/valor de estaciones + bounds + resolution
- salida: grilla 2D numpy (filas = lat sur->norte, columnas = lon oeste->este)
"""
from __future__ import annotations

import logging

import numpy as np
from pykrige.ok import OrdinaryKriging

from src.features.maps.domain.idw import GeoBounds, grid_axes

logger = logging.getLogger(__name__)


def kriging_grid(
    station_lats: np.ndarray | list[float],
    station_lons: np.ndarray | list[float],
    values: np.ndarray | list[float],
    bounds: GeoBounds,
    resolution: int,
    *,
    variogram_model: str = "linear",
) -> np.ndarray:
    """Interpola valores con Ordinary Kriging.

    Lanza ValueError si no hay suficientes datos o si el variograma falla.
    """
    lat_stations = np.asarray(station_lats, dtype=np.float64)
    lon_stations = np.asarray(station_lons, dtype=np.float64)
    station_values = np.asarray(values, dtype=np.float64)

    if lat_stations.size == 0 or lon_stations.size == 0 or station_values.size == 0:
        raise ValueError("Se requiere al menos una estación con valor")
    if not (lat_stations.size == lon_stations.size == station_values.size):
        raise ValueError("lats, lons y values deben tener la misma longitud")
    if not np.all(np.isfinite(station_values)):
        raise ValueError("Los valores de las estaciones deben ser finitos")
    if station_values.size < 3:
        raise ValueError("Kriging requiere al menos 3 estaciones con datos")

    lat_axis, lon_axis = grid_axes(bounds, resolution)

    # PyKrige usa coordenadas x,y (lon,lat). gridx/gridy son 1D.
    # execute('grid', gridx, gridy) devuelve arrays con shape (len(gridy), len(gridx))
    # que corresponde a (lat, lon) = (filas, columnas) — igual que IDW.
    errors: list[str] = []
    for model in [variogram_model, "linear", "spherical", "power"]:
        try:
            ok = OrdinaryKriging(
                lon_stations,
                lat_stations,
                station_values,
                variogram_model=model,
                verbose=False,
                enable_plotting=False,
                coordinates_type="geographic",
            )
            z, _ss = ok.execute("grid", lon_axis, lat_axis)
            grid = np.asarray(z, dtype=np.float64)
            if grid.shape != (resolution, resolution):
                grid = grid.reshape(resolution, resolution)
            if not np.all(np.isfinite(grid)):
                raise ValueError(f"Resultado no finito con variograma '{model}'")
            return np.round(grid, 6)
        except Exception as exc:  # noqa: BLE001 - fallback entre modelos
            errors.append(f"{model}: {exc}")
            logger.warning("Kriging falló con modelo %s: %s", model, exc)
            continue

    raise ValueError(
        "No se pudo calcular Kriging con los datos disponibles. "
        + " | ".join(errors[:2])
    )
