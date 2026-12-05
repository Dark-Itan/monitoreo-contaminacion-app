"""Deteccion de zonas criticas sobre un grid interpolado con scipy."""
from __future__ import annotations

import numpy as np
from scipy.ndimage import label

from src.features.maps.domain.entities import CriticalZone
from src.features.maps.domain.idw import GeoBounds, grid_axes


def find_critical_zones(
    grid: np.ndarray | list[list[float]],
    bounds: GeoBounds,
    threshold: float,
) -> list[CriticalZone]:
    """Agrupa celdas con valor > threshold en componentes conexas (4-vecinos).

    Retorna los centroides geograficos, el maximo valor y el numero de celdas
    de cada zona. El resultado se ordena por valor maximo descendente para que
    sea estable entre llamadas.
    """
    array = np.asarray(grid, dtype=np.float64)
    if array.ndim != 2:
        raise ValueError("El grid debe ser una matriz 2D")
    if array.shape[0] != array.shape[1]:
        raise ValueError("El grid debe ser cuadrado")
    if array.shape[0] < 2:
        raise ValueError("El grid debe tener al menos 2x2 celdas")

    mask = array > threshold
    labeled, component_count = label(mask)
    if component_count == 0:
        return []

    resolution = array.shape[0]
    lat_axis, lon_axis = grid_axes(bounds, resolution)

    zones: list[CriticalZone] = []
    for component in range(1, component_count + 1):
        rows, cols = np.where(labeled == component)
        if rows.size == 0:
            continue
        component_values = array[rows, cols]
        zones.append(
            CriticalZone(
                centroid_lat=float(lat_axis[rows].mean()),
                centroid_lon=float(lon_axis[cols].mean()),
                max_value=float(component_values.max()),
                cell_count=int(rows.size),
            )
        )

    zones.sort(key=lambda zone: (-zone.max_value, -zone.cell_count))
    return zones
