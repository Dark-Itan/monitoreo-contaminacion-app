"""Puertos de salida del feature geography."""
from __future__ import annotations

from typing import Protocol
from uuid import UUID

from .entities import GeoPoint, GeoPolygon


class GeoPointRepository(Protocol):
    def list_all(self) -> list[GeoPoint]: ...

    def get_by_id(self, point_id: UUID) -> GeoPoint | None: ...

    def add(self, point: GeoPoint) -> GeoPoint: ...

    def add_many(self, points: list[GeoPoint]) -> int: ...

    def save(self, point: GeoPoint) -> GeoPoint: ...

    def delete(self, point_id: UUID) -> bool: ...


class GeoPolygonRepository(Protocol):
    def list_all(self) -> list[GeoPolygon]: ...

    def add(self, polygon: GeoPolygon) -> GeoPolygon: ...
