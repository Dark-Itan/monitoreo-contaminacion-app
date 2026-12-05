"""Casos de uso del feature stations."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.features.stations.application.schemas import StationCreate, StationUpdate
from src.features.stations.domain.entities import Station
from src.features.stations.domain.errors import (
    StationCodeAlreadyExistsError,
    StationNotFoundError,
    ZoneNotFoundError,
)
from src.features.stations.domain.repositories import (
    StationRepository,
    ZoneRepository,
)


class StationService:
    def __init__(
        self,
        stations: StationRepository,
        zones: ZoneRepository,
    ) -> None:
        self._stations = stations
        self._zones = zones

    def create(self, data: StationCreate) -> Station:
        if self._stations.get_by_code(data.code) is not None:
            raise StationCodeAlreadyExistsError()
        if data.zone_id is not None and not self._zones.exists(data.zone_id):
            raise ZoneNotFoundError()

        station = Station(
            id=uuid4(),
            name=data.name,
            code=data.code,
            description=data.description,
            lat=data.lat,
            lon=data.lon,
            elevation_m=data.elevation_m,
            is_active=True,
            zone_id=data.zone_id,
            created_at=datetime.now(timezone.utc),
        )
        return self._stations.add(station)

    def list_stations(
        self,
        *,
        is_active: bool | None = None,
        zone_id: UUID | None = None,
    ) -> list[Station]:
        return self._stations.list_all(is_active=is_active, zone_id=zone_id)

    def get(self, station_id: UUID) -> Station:
        station = self._stations.get_by_id(station_id)
        if station is None:
            raise StationNotFoundError()
        return station

    def update(self, station_id: UUID, data: StationUpdate) -> Station:
        current = self.get(station_id)
        changes = {
            field: getattr(data, field)
            for field in ("name", "description", "is_active")
            if getattr(data, field) is not None
        }
        return self._stations.save(replace(current, **changes))

    def delete(self, station_id: UUID) -> None:
        if not self._stations.delete(station_id):
            raise StationNotFoundError()

    def toggle(self, station_id: UUID) -> Station:
        current = self.get(station_id)
        return self._stations.save(replace(current, is_active=not current.is_active))
