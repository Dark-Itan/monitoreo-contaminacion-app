"""Entidad del dominio de estaciones."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from uuid import UUID


@dataclass(frozen=True, slots=True)
class Station:
    id: UUID
    name: str
    code: str
    description: str
    lat: float
    lon: float
    elevation_m: float
    is_active: bool
    zone_id: UUID | None
    created_at: datetime
