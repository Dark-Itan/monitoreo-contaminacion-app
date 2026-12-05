"""Puertos de salida del feature stations."""
from __future__ import annotations

from typing import Protocol
from uuid import UUID

from src.features.stations.domain.entities import Station


class StationRepository(Protocol):
    def list_all(
        self,
        *,
        is_active: bool | None = None,
        zone_id: UUID | None = None,
    ) -> list[Station]: ...

    def get_by_id(self, station_id: UUID) -> Station | None: ...

    def get_by_code(self, code: str) -> Station | None: ...

    def add(self, station: Station) -> Station: ...

    def save(self, station: Station) -> Station: ...

    def delete(self, station_id: UUID) -> bool: ...


class ZoneRepository(Protocol):
    """Puerto para validar que la zona (poligono) referenciada existe."""

    def exists(self, zone_id: UUID) -> bool: ...
