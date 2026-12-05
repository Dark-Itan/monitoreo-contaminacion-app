"""Entidades del dominio geografico."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class GeoPoint:
    id: UUID
    name: str
    lat: float
    lon: float
    elevation_m: float
    created_at: datetime


@dataclass(frozen=True, slots=True)
class GeoPolygon:
    id: UUID
    name: str
    # Lista de vertices [lon, lat]; el primero y el ultimo son iguales.
    coordinates: tuple[tuple[float, float], ...]
    created_at: datetime
