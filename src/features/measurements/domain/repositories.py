"""Puertos de salida del feature measurements."""
from __future__ import annotations

from datetime import datetime
from typing import Protocol
from uuid import UUID

from src.features.measurements.domain.entities import Measurement, StationRef
from src.features.measurements.domain.pollutants import Pollutant


class MeasurementRepository(Protocol):
    def add(self, measurement: Measurement) -> Measurement: ...

    def add_many(self, measurements: list[Measurement]) -> int: ...

    def get_by_id(self, measurement_id: UUID) -> Measurement | None: ...

    def list_all(
        self,
        *,
        station_id: UUID | None,
        pollutant: Pollutant | None,
        date_from: datetime | None,
        date_to: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[Measurement], int]: ...

    def save(self, measurement: Measurement) -> Measurement: ...

    def delete(self, measurement_id: UUID) -> bool: ...


class StationLookup(Protocol):
    def find_by_id(self, station_id: UUID) -> StationRef | None: ...

    def find_by_code(self, code: str) -> StationRef | None: ...
