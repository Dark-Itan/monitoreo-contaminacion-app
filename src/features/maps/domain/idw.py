"""Interpolacion Inverse Distance Weighting (IDW) con numpy puro.

La distancia usa una correccion por latitud (cos(lat)) para que un grado de
longitud no se trate igual en el ecuador que cerca de los polos. Los puntos
del grid que coinciden exactamente con una estacion (distancia 0) toman el
valor real de esa estacion, evitando dividir por cero.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np

# Limites validos del contrato para no generar grids fuera del planeta.
_MIN_LAT = -90.0
_MAX_LAT = 90.0
_MIN_LON = -180.0
_MAX_LON = 180.0


@dataclass(frozen=True, slots=True)
class GeoBounds:
    min_lat: float
    max_lat: float
    min_lon: float
    max_lon: float


def compute_bounds(
    lats: np.ndarray | list[float],
    lons: np.ndarray | list[float],
    *,
    padding_ratio: float = 0.05,
    min_padding: float = 0.005,
) -> GeoBounds:
    """Calcula bounds con padding para que las estaciones no queden en el borde.

    Si todas las estaciones comparten latitud (o longitud), el padding minimo
    evita un grid degenerado de ancho o alto cero.
    """
    lat_array = np.asarray(lats, dtype=np.float64)
    lon_array = np.asarray(lons, dtype=np.float64)
    if lat_array.size == 0 or lon_array.size == 0:
        raise ValueError("Se requiere al menos una estacion")
    if lat_array.shape != lon_array.shape:
        raise ValueError("lats y lons deben tener la misma longitud")

    min_lat = float(lat_array.min())
    max_lat = float(lat_array.max())
    min_lon = float(lon_array.min())
    max_lon = float(lon_array.max())

    lat_pad = max((max_lat - min_lat) * padding_ratio, min_padding)
    lon_pad = max((max_lon - min_lon) * padding_ratio, min_padding)

    return GeoBounds(
        min_lat=round(max(_MIN_LAT, min_lat - lat_pad), 6),
        max_lat=round(min(_MAX_LAT, max_lat + lat_pad), 6),
        min_lon=round(max(_MIN_LON, min_lon - lon_pad), 6),
        max_lon=round(min(_MAX_LON, max_lon + lon_pad), 6),
    )


def grid_axes(
    bounds: GeoBounds,
    resolution: int,
) -> tuple[np.ndarray, np.ndarray]:
    """Devuelve los ejes (lat, lon) del grid. Filas = lat, columnas = lon."""
    if resolution < 2:
        raise ValueError("resolution debe ser >= 2")
    lat_axis = np.linspace(
        bounds.min_lat, bounds.max_lat, resolution, dtype=np.float64
    )
    lon_axis = np.linspace(
        bounds.min_lon, bounds.max_lon, resolution, dtype=np.float64
    )
    return lat_axis, lon_axis


def idw_grid(
    station_lats: np.ndarray | list[float],
    station_lons: np.ndarray | list[float],
    values: np.ndarray | list[float],
    bounds: GeoBounds,
    resolution: int,
    *,
    power: float = 2.0,
) -> np.ndarray:
    """Interpola valores de estaciones sobre un grid regular.

    Retorna una matriz (resolution x resolution) con filas = latitud y
    columnas = longitud. Es determinista: los mismos datos y bounds producen
    exactamente el mismo resultado.
    """
    lat_stations = np.asarray(station_lats, dtype=np.float64)
    lon_stations = np.asarray(station_lons, dtype=np.float64)
    station_values = np.asarray(values, dtype=np.float64)

    if (
        lat_stations.size == 0
        or lon_stations.size == 0
        or station_values.size == 0
    ):
        raise ValueError("Se requiere al menos una estacion con valor")
    if not (
        lat_stations.size == lon_stations.size == station_values.size
    ):
        raise ValueError("lats, lons y values deben tener la misma longitud")
    if power <= 0:
        raise ValueError("power debe ser > 0")
    if not np.all(np.isfinite(station_values)):
        raise ValueError("Los valores de las estaciones deben ser finitos")

    lat_axis, lon_axis = grid_axes(bounds, resolution)
    lon_grid, lat_grid = np.meshgrid(lon_axis, lat_axis)
    grid_lats = lat_grid.ravel()
    grid_lons = lon_grid.ravel()

    # Con una sola estacion la interpolacion es constante en todo el grid.
    if station_values.size == 1:
        result = np.full(
            grid_lats.shape, station_values[0], dtype=np.float64
        )
        return result.reshape(resolution, resolution).round(6)

    # Distancia cuadrada con correccion por latitud (cos del punto medio).
    lat_stations_col = lat_stations[:, None]
    lon_stations_col = lon_stations[:, None]
    delta_lat = grid_lats[None, :] - lat_stations_col
    cos_lat = np.cos(
        np.radians((grid_lats[None, :] + lat_stations_col) / 2.0)
    )
    delta_lon = (grid_lons[None, :] - lon_stations_col) * cos_lat
    distance_sq = delta_lat * delta_lat + delta_lon * delta_lon

    # Celdas que coinciden exactamente con una estacion: valor real promedio
    # de las estaciones coincidentes (normalmente una sola).
    exact_mask = distance_sq == 0.0
    exact_cells = exact_mask.any(axis=0)

    weights = np.zeros_like(distance_sq)
    nonzero_mask = ~exact_mask
    weights[nonzero_mask] = np.power(
        distance_sq[nonzero_mask], -power / 2.0
    )
    weighted_sum = (weights * station_values[:, None]).sum(axis=0)
    weight_total = weights.sum(axis=0)
    interpolated = weighted_sum / np.maximum(weight_total, 1e-300)

    if exact_cells.any():
        exact_values = (exact_mask * station_values[:, None]).sum(axis=0)
        exact_counts = exact_mask.sum(axis=0)
        exact_result = exact_values / np.maximum(exact_counts, 1)
        interpolated = np.where(exact_cells, exact_result, interpolated)

    return interpolated.reshape(resolution, resolution).round(6)
