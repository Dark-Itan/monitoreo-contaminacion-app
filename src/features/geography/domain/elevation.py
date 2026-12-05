"""Generacion determinista de un grid de elevacion simulado.

La funcion usa exclusivamente latitud/longitud absolutas (no indices ni
semillas aleatorias), de modo que la misma zona siempre produce exactamente
los mismos valores, con cualquier resolucion.
"""
from __future__ import annotations

import numpy as np


def simulate_elevation_grid(
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    resolution: int,
) -> np.ndarray:
    """Devuelve una matriz (resolution x resolution) de elevaciones en metros.

    Filas = latitud (sur -> norte), columnas = longitud (oeste -> este).
    """
    if resolution < 2:
        raise ValueError("resolution debe ser >= 2")

    lat_axis = np.linspace(min_lat, max_lat, resolution, dtype=np.float64)
    lon_axis = np.linspace(min_lon, max_lon, resolution, dtype=np.float64)
    lon_grid, lat_grid = np.meshgrid(lon_axis, lat_axis)

    # Terreno simulado: suma de ondas multi-frecuencia + rugosidad determinista.
    terrain = (
        180.0
        + 140.0 * np.sin(np.radians(lat_grid * 2.1)) * np.cos(np.radians(lon_grid * 1.7))
        + 70.0 * np.sin(np.radians(lat_grid * 5.3 + lon_grid * 3.9))
        + 28.0 * np.cos(np.radians(lat_grid * 11.7 - lon_grid * 9.1))
        + 12.0 * np.sin(lat_grid * 37.0 + lon_grid * 53.0)
    )

    # Rango valido de elevacion del contrato.
    return np.clip(terrain, -500.0, 9000.0).round(2)
