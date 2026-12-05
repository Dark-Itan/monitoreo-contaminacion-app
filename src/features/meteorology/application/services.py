"""Casos de uso del feature meteorology."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.core.exceptions import ValidationAppError
from src.features.meteorology.application.schemas import MeteoCreate
from src.features.meteorology.domain.entities import MeteoRecord, StationRef
from src.features.meteorology.domain.errors import (
    StationInactiveError,
    StationNotFoundError,
)
from src.features.meteorology.domain.repositories import (
    MeteoRepository,
    StationLookup,
)


def _to_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class MeteoService:
    def __init__(
        self,
        records: MeteoRepository,
        stations: StationLookup,
    ) -> None:
        self._records = records
        self._stations = stations

    def create(self, data: MeteoCreate) -> MeteoRecord:
        station = self._require_active_station(data.station_id)
        record = MeteoRecord(
            id=uuid4(),
            station_id=station.id,
            temperature_c=data.temperature_c,
            wind_speed_ms=data.wind_speed_ms,
            wind_direction_deg=data.wind_direction_deg,
            recorded_at=data.recorded_at,
            created_at=datetime.now(timezone.utc),
        )
        return self._records.add(record)

    def list_records(
        self,
        *,
        station_id: UUID | None,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> list[MeteoRecord]:
        normalized_from = _to_utc(date_from)
        normalized_to = _to_utc(date_to)
        if (
            normalized_from is not None
            and normalized_to is not None
            and normalized_from > normalized_to
        ):
            raise ValidationAppError(
                "El rango de fechas es invalido",
                fields={"from": "Debe ser menor o igual que 'to'"},
            )
        return self._records.list_all(
            station_id=station_id,
            date_from=normalized_from,
            date_to=normalized_to,
        )

    def _require_active_station(self, station_id: UUID) -> StationRef:
        station = self._stations.find_by_id(station_id)
        if station is None:
            raise StationNotFoundError()
        if not station.is_active:
            raise StationInactiveError()
        return station
