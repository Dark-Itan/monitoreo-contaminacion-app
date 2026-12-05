"""Puertos de salida del feature meteorology."""
from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from src.features.meteorology.domain.entities import MeteoRecord, StationRef


class MeteoRepository(Protocol):
    def add(self, record: MeteoRecord) -> MeteoRecord: ...

    def list_all(
        self,
        *,
        station_id: UUID | None,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> list[MeteoRecord]: ...


class StationLookup(Protocol):
    def find_by_id(self, station_id: UUID) -> StationRef | None: ...
