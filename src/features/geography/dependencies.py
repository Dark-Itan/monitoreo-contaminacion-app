"""Providers de FastAPI para geography."""
from __future__ import annotations

from fastapi import Depends

from src.core.database import UnitOfWork, get_uow
from src.features.geography.application.services import (
    ElevationService,
    GeoPointService,
    GeoPolygonService,
)
from src.features.geography.infrastructure.repository import (
    SqlAlchemyGeoPointRepository,
    SqlAlchemyGeoPolygonRepository,
)


def get_point_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyGeoPointRepository:
    return SqlAlchemyGeoPointRepository(uow.session)


def get_polygon_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyGeoPolygonRepository:
    return SqlAlchemyGeoPolygonRepository(uow.session)


def get_point_service(
    points: SqlAlchemyGeoPointRepository = Depends(get_point_repository),
) -> GeoPointService:
    return GeoPointService(points)


def get_polygon_service(
    polygons: SqlAlchemyGeoPolygonRepository = Depends(get_polygon_repository),
) -> GeoPolygonService:
    return GeoPolygonService(polygons)


def get_elevation_service() -> ElevationService:
    return ElevationService()
