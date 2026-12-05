"""Casos de uso del feature geography."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.features.geography.application.csv_import import parse_geo_points_csv
from src.features.geography.application.schemas import (
    BBox,
    ElevationBounds,
    ElevationGridResponse,
    GeoPointCreate,
    GeoPointUpdate,
    ImportResult,
)
from src.features.geography.domain.elevation import simulate_elevation_grid
from src.features.geography.domain.entities import GeoPoint, GeoPolygon
from src.features.geography.domain.errors import GeoPointNotFoundError
from src.features.geography.domain.repositories import (
    GeoPointRepository,
    GeoPolygonRepository,
)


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


class ElevationService:
    def generate(self, bbox: BBox, resolution: int) -> ElevationGridResponse:
        grid = simulate_elevation_grid(
            min_lat=bbox.min_lat,
            max_lat=bbox.max_lat,
            min_lon=bbox.min_lon,
            max_lon=bbox.max_lon,
            resolution=resolution,
        )
        return ElevationGridResponse(
            grid=grid.tolist(),
            bounds=ElevationBounds(
                min_lat=bbox.min_lat,
                max_lat=bbox.max_lat,
                min_lon=bbox.min_lon,
                max_lon=bbox.max_lon,
            ),
        )
