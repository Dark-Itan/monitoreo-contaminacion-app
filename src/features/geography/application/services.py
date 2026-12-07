"""Casos de uso del feature geography."""
from __future__ import annotations

import logging
import time
from dataclasses import replace
from datetime import datetime, timezone
from typing import Any
from uuid import UUID, uuid4

import httpx

from src.core.exceptions import BadRequestError
from src.features.geography.application.csv_import import parse_geo_points_csv
from src.features.geography.application.schemas import (
    BBox,
    ElevationBounds,
    ElevationGridResponse,
    GeoPointCreate,
    GeoPointUpdate,
    ImportResult,
)
from src.features.geography.domain.entities import GeoPoint, GeoPolygon
from src.features.geography.domain.errors import GeoPointNotFoundError
from src.features.geography.domain.repositories import (
    GeoPointRepository,
    GeoPolygonRepository,
)

logger = logging.getLogger(__name__)


class GeoPointService:
    def __init__(self, points: GeoPointRepository) -> None:
        self._points = points

    def create(self, data: GeoPointCreate) -> GeoPoint:
        point = GeoPoint(
            id=uuid4(),
            name=data.name,
            lat=data.lat,
            lon=data.lon,
            elevation_m=data.elevation_m,
            created_at=datetime.now(timezone.utc),
        )
        return self._points.add(point)

    def list_points(self) -> list[GeoPoint]:
        return self._points.list_all()

    def update(self, point_id: UUID, data: GeoPointUpdate) -> GeoPoint:
        current = self._points.get_by_id(point_id)
        if current is None:
            raise GeoPointNotFoundError()

        changes = {
            field: getattr(data, field)
            for field in ("name", "lat", "lon", "elevation_m")
            if getattr(data, field) is not None
        }
        return self._points.save(replace(current, **changes))

    def delete(self, point_id: UUID) -> None:
        if not self._points.delete(point_id):
            raise GeoPointNotFoundError()

    def import_csv(self, content: bytes) -> ImportResult:
        valid_rows, errors = parse_geo_points_csv(content)
        now = datetime.now(timezone.utc)
        points = [
            GeoPoint(
                id=uuid4(),
                name=row.name,
                lat=row.lat,
                lon=row.lon,
                elevation_m=row.elevation_m,
                created_at=now,
            )
            for row in valid_rows
        ]
        inserted = self._points.add_many(points) if points else 0
        return ImportResult(inserted=inserted, errors=errors)


class GeoPolygonService:
    def __init__(self, polygons: GeoPolygonRepository) -> None:
        self._polygons = polygons

    def create(
        self,
        name: str,
        coordinates: list[list[float]],
    ) -> GeoPolygon:
        polygon = GeoPolygon(
            id=uuid4(),
            name=name,
            coordinates=tuple((pair[0], pair[1]) for pair in coordinates),
            created_at=datetime.now(timezone.utc),
        )
        return self._polygons.add(polygon)

    def list_polygons(self) -> list[GeoPolygon]:
        return self._polygons.list_all()

    def delete(self, polygon_id: UUID) -> None:
        if not self._polygons.delete(polygon_id):
            raise GeoPointNotFoundError()


class ElevationService:
    """Obtiene elevaciones reales desde OpenTopoData (SRTM 30m). Sin simulación."""

    OPENTOPO_URL = "https://api.opentopodata.org/v1/srtm30m"
    MAX_LOCATIONS_PER_REQUEST = 100
    REQUEST_TIMEOUT_SECONDS = 20.0

    def _build_points(self, bbox: BBox, resolution: int) -> list[tuple[float, float]]:
        # row 0 = south (min_lat) -> north (max_lat), col 0 = west -> east
        lats = [
            bbox.min_lat + (i / (resolution - 1)) * (bbox.max_lat - bbox.min_lat)
            for i in range(resolution)
        ]
        lons = [
            bbox.min_lon + (i / (resolution - 1)) * (bbox.max_lon - bbox.min_lon)
            for i in range(resolution)
        ]
        return [(lat, lon) for lat in lats for lon in lons]

    def _fetch_elevations(self, points: list[tuple[float, float]]) -> list[float]:
        elevations: list[float] = []
        chunks = [points[i : i + self.MAX_LOCATIONS_PER_REQUEST] for i in range(0, len(points), self.MAX_LOCATIONS_PER_REQUEST)]
        with httpx.Client(timeout=self.REQUEST_TIMEOUT_SECONDS) as client:
            for index, chunk in enumerate(chunks):
                locations = "|".join(f"{lat:.6f},{lon:.6f}" for lat, lon in chunk)
                try:
                    response = client.get(self.OPENTOPO_URL, params={"locations": locations})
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
                    elevations.append(float(elevation) if elevation is not None else 0.0)

                # Respeta rate limit público (1 req/seg) entre lotes.
                if index < len(chunks) - 1:
                    time.sleep(1.1)

        return elevations

    def generate(self, bbox: BBox, resolution: int) -> ElevationGridResponse:
        if resolution < 2 or resolution > 50:
            raise BadRequestError(
                "La resolución debe estar entre 2 y 50 para consulta de elevación real.",
                fields={"resolution": "Use un valor entre 2 y 50"},
            )

        points = self._build_points(bbox, resolution)
        elevations = self._fetch_elevations(points)

        grid: list[list[float]] = []
        idx = 0
        for _lat_i in range(resolution):
            row: list[float] = []
            for _lon_i in range(resolution):
                row.append(elevations[idx])
                idx += 1
            grid.append(row)

        return ElevationGridResponse(
            grid=grid,
            bounds=ElevationBounds(
                min_lat=bbox.min_lat,
                max_lat=bbox.max_lat,
                min_lon=bbox.min_lon,
                max_lon=bbox.max_lon,
            ),
            resolution=resolution,
            source="opentopodata-srtm30m",
        )
