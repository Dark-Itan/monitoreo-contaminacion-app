"""Repositorios SQLAlchemy del feature geography."""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.features.geography.domain.entities import GeoPoint, GeoPolygon
from src.features.geography.infrastructure.models import (
    GeoPointModel,
    GeoPolygonModel,
)


class SqlAlchemyGeoPointRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[GeoPoint]:
        rows = self._session.scalars(
            select(GeoPointModel).order_by(GeoPointModel.created_at, GeoPointModel.name)
        ).all()
        return [self._to_entity(row) for row in rows]

    def get_by_id(self, point_id: UUID) -> GeoPoint | None:
        row = self._session.get(GeoPointModel, point_id)
        return self._to_entity(row) if row is not None else None

    def add(self, point: GeoPoint) -> GeoPoint:
        row = self._to_model(point)
        self._session.add(row)
        self._session.flush()
        return self._to_entity(row)

    def add_many(self, points: list[GeoPoint]) -> int:
        self._session.add_all([self._to_model(point) for point in points])
        self._session.flush()
        return len(points)

    def save(self, point: GeoPoint) -> GeoPoint:
        row = self._session.get(GeoPointModel, point.id)
        if row is None:
            raise LookupError("El punto ya no existe")
        row.name = point.name
        row.lat = point.lat
        row.lon = point.lon
        row.elevation_m = point.elevation_m
        self._session.flush()
        return self._to_entity(row)

    def delete(self, point_id: UUID) -> bool:
        row = self._session.get(GeoPointModel, point_id)
        if row is None:
            return False
        self._session.delete(row)
        self._session.flush()
        return True

    @staticmethod
    def _to_model(point: GeoPoint) -> GeoPointModel:
        return GeoPointModel(
            id=point.id,
            name=point.name,
            lat=point.lat,
            lon=point.lon,
            elevation_m=point.elevation_m,
            created_at=point.created_at,
        )

    @staticmethod
    def _to_entity(row: GeoPointModel) -> GeoPoint:
        return GeoPoint(
            id=row.id,
            name=row.name,
            lat=row.lat,
            lon=row.lon,
            elevation_m=row.elevation_m,
            created_at=row.created_at,
        )


class SqlAlchemyGeoPolygonRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(self) -> list[GeoPolygon]:
        rows = self._session.scalars(
            select(GeoPolygonModel).order_by(
                GeoPolygonModel.created_at, GeoPolygonModel.name
            )
        ).all()
        return [self._to_entity(row) for row in rows]

    def add(self, polygon: GeoPolygon) -> GeoPolygon:
        row = GeoPolygonModel(
            id=polygon.id,
            name=polygon.name,
            coordinates=[[lon, lat] for lon, lat in polygon.coordinates],
            created_at=polygon.created_at,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_entity(row)

    def delete(self, polygon_id: UUID) -> bool:
        row = self._session.get(GeoPolygonModel, polygon_id)
        if row is None:
            return False
        self._session.delete(row)
        self._session.flush()
        return True

    @staticmethod
    def _to_entity(row: GeoPolygonModel) -> GeoPolygon:
        return GeoPolygon(
            id=row.id,
            name=row.name,
            coordinates=tuple(
                (float(pair[0]), float(pair[1])) for pair in row.coordinates
            ),
            created_at=row.created_at,
        )
