"""Casos de uso del feature maps."""
from __future__ import annotations

from datetime import date, datetime, time, timedelta, timezone

import numpy as np

from src.core.exceptions import BadRequestError
from src.features.maps.domain.critical_zones import find_critical_zones
from src.features.maps.domain.entities import (
    CriticalZone,
    Heatmap,
    InterpolationMethod,
    StationSample,
)
from src.features.maps.domain.errors import (
    MapDataNotFoundError,
    UnsupportedInterpolationMethodError,
)
from src.features.maps.domain.idw import GeoBounds, compute_bounds, idw_grid
from src.features.maps.domain.kriging import kriging_grid
from src.features.maps.domain.repositories import MapDataRepository
from src.features.measurements.domain.pollutants import Pollutant


def _day_range(day: date, hour: int | None = None) -> tuple[datetime, datetime]:
    """Rango UTC [inicio del dia, inicio del dia siguiente) o de una hora específica."""
    start = datetime.combine(day, time.min, tzinfo=timezone.utc)
    if hour is None:
        return start, start + timedelta(days=1)
    hour_start = start + timedelta(hours=hour)
    return hour_start, hour_start + timedelta(hours=1)


class HeatmapService:
    def __init__(self, data: MapDataRepository) -> None:
        self._data = data

    def build_heatmap(
        self,
        *,
        pollutant: Pollutant,
        day: date,
        method: InterpolationMethod,
        resolution: int,
        hour: int | None = None,
    ) -> Heatmap:
        if method not in (InterpolationMethod.IDW, InterpolationMethod.KRIGING):
            raise UnsupportedInterpolationMethodError()

        samples, bounds, grid = self._interpolate(
            pollutant=pollutant,
            day=day,
            resolution=resolution,
            method=method,
            hour=hour,
        )
        return Heatmap(
            pollutant=pollutant,
            method=method,
            bounds=bounds,
            grid=grid.round(6).tolist(),
            resolution=resolution,
            stations=samples,
            is_interpolated=True,
            generated_at=datetime.now(timezone.utc),
        )

    def critical_zones(
        self,
        *,
        pollutant: Pollutant,
        day: date,
        threshold: float,
        resolution: int = 50,
        method: InterpolationMethod = InterpolationMethod.IDW,
        hour: int | None = None,
    ) -> list[CriticalZone]:
        _, bounds, grid = self._interpolate(
            pollutant=pollutant,
            day=day,
            resolution=resolution,
            method=method,
            hour=hour,
        )
        return find_critical_zones(grid, bounds, threshold)

    def _interpolate(
        self,
        *,
        pollutant: Pollutant,
        day: date,
        resolution: int,
        method: InterpolationMethod = InterpolationMethod.IDW,
        hour: int | None = None,
    ) -> tuple[list[StationSample], GeoBounds, np.ndarray]:
        day_start, day_end = _day_range(day, hour)
        samples = self._data.station_values(
            pollutant=pollutant,
            day_start=day_start,
            day_end=day_end,
        )
        if not samples:
            raise MapDataNotFoundError()

        bounds = compute_bounds(
            [sample.lat for sample in samples],
            [sample.lon for sample in samples],
        )
        lats = np.array([sample.lat for sample in samples], dtype=np.float64)
        lons = np.array([sample.lon for sample in samples], dtype=np.float64)
        values = np.array([sample.value for sample in samples], dtype=np.float64)

        if method == InterpolationMethod.KRIGING:
            try:
                grid = kriging_grid(
                    station_lats=lats,
                    station_lons=lons,
                    values=values,
                    bounds=bounds,
                    resolution=resolution,
                )
            except ValueError as exc:
                raise BadRequestError(
                    str(exc),
                    code="KRIGING_ERROR",
                    fields={"method": "No se pudo calcular Kriging con los datos disponibles"},
                ) from exc
        else:
            grid = idw_grid(
                station_lats=lats,
                station_lons=lons,
                values=values,
                bounds=bounds,
                resolution=resolution,
            )
        return samples, bounds, grid
