"""Obtiene elevaciones reales desde OpenTopoData (SRTM 30m)."""
from __future__ import annotations

import logging
from typing import Any

import httpx

from src.core.exceptions import BadRequestError
from src.features.geo.application.schemas import ElevationBounds, ElevationResponse

logger = logging.getLogger(__name__)

OPENTOPO_URL = "https://api.opentopodata.org/v1/srtm30m"
# API publica: max 100 locations por request.
MAX_LOCATIONS_PER_REQUEST = 100
REQUEST_TIMEOUT_SECONDS = 20.0


def _build_points(
    bounds: ElevationBounds, resolution: int
) -> list[tuple[float, float]]:
    """Genera puntos (lat, lon) en grilla regular. row 0 = south, last = north."""
    lats: list[float] = []
    lons: list[float] = []
    for i in range(resolution):
        t = i / (resolution - 1) if resolution > 1 else 0.0
        lats.append(bounds.min_lat + t * (bounds.max_lat - bounds.min_lat))
        lons.append(bounds.min_lon + t * (bounds.max_lon - bounds.min_lon))
    points: list[tuple[float, float]] = []
    for lat in lats:
        for lon in lons:
            points.append((lat, lon))
    return points


def _chunked(items: list[tuple[float, float]], size: int) -> list[list[tuple[float, float]]]:
    return [items[i : i + size] for i in range(0, len(items), size)]


def _fetch_elevations(points: list[tuple[float, float]]) -> list[float]:
    elevations: list[float] = []
    chunks = _chunked(points, MAX_LOCATIONS_PER_REQUEST)
    with httpx.Client(timeout=REQUEST_TIMEOUT_SECONDS) as client:
        for index, chunk in enumerate(chunks):
            locations = "|".join(f"{lat:.6f},{lon:.6f}" for lat, lon in chunk)
            try:
                response = client.get(OPENTOPO_URL, params={"locations": locations})
                response.raise_for_status()
                payload: dict[str, Any] = response.json()
            except httpx.TimeoutException as exc:
                logger.exception("Timeout consultando OpenTopoData")
                raise BadRequestError(
                    "El servicio de elevación tardó demasiado en responder. Intenta de nuevo.",
                    code="ELEVATION_TIMEOUT",
                ) from exc
            except httpx.HTTPError as exc:
                logger.exception("Error HTTP consultando OpenTopoData")
                raise BadRequestError(
                    "No se pudo obtener la elevación real del terreno en este momento.",
                    code="ELEVATION_PROVIDER_ERROR",
                ) from exc
            except ValueError as exc:
                logger.exception("Respuesta inválida de OpenTopoData")
                raise BadRequestError(
                    "La respuesta del proveedor de elevación no fue válida.",
                    code="ELEVATION_PROVIDER_INVALID_RESPONSE",
                ) from exc

            results = payload.get("results")
            if not isinstance(results, list) or len(results) != len(chunk):
                logger.error("OpenTopoData devolvió resultados incompletos: %s", payload)
                raise BadRequestError(
                    "El proveedor de elevación devolvió datos incompletos.",
                    code="ELEVATION_PROVIDER_INCOMPLETE",
                )

            for item in results:
                elevation = item.get("elevation") if isinstance(item, dict) else None
                if elevation is None:
                    # Algunos puntos (mar/zonas sin dato) pueden venir nulos; usamos 0.0 como fallback seguro.
                    elevations.append(0.0)
                else:
                    elevations.append(float(elevation))

            # Respetar rate limit público (1 req/seg) entre lotes.
            if index < len(chunks) - 1:
                import time

                time.sleep(1.1)

    return elevations


def get_real_elevation(
    *,
    min_lat: float,
    max_lat: float,
    min_lon: float,
    max_lon: float,
    resolution: int,
) -> ElevationResponse:
    if min_lat >= max_lat or min_lon >= max_lon:
        raise BadRequestError(
            "El bounding box es inválido.",
            fields={"bounds": "min debe ser menor que max"},
        )
    if resolution < 2 or resolution > 50:
        raise BadRequestError(
            "La resolución debe estar entre 2 y 50.",
            fields={"resolution": "Use un valor entre 2 y 50"},
        )

    bounds = ElevationBounds(
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
    )
    points = _build_points(bounds, resolution)
    elevations = _fetch_elevations(points)

    grid: list[list[float]] = []
    idx = 0
    for _lat_i in range(resolution):
        row: list[float] = []
        for _lon_i in range(resolution):
            row.append(elevations[idx])
            idx += 1
        grid.append(row)

    return ElevationResponse(
        bounds=bounds,
        resolution=resolution,
        grid=grid,
        source="opentopodata-srtm30m",
    )
