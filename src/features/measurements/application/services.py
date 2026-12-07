"""Casos de uso del feature measurements."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.core.exceptions import ValidationAppError
from src.core.schemas import ImportResult
from src.features.measurements.application.csv_import import parse_measurement_csv
from src.features.measurements.application.schemas import (
    MeasurementCreate,
    MeasurementUpdate,
)
from src.features.measurements.domain.entities import Measurement, StationRef
from src.features.measurements.domain.errors import (
    InvalidMeasurementError,
    MeasurementNotFoundError,
    StationInactiveError,
    StationNotFoundError,
)
from src.features.measurements.domain.pollutants import (
    Pollutant,
    Unit,
    validate_unit,
    validate_value,
)
from src.features.measurements.domain.repositories import (
    MeasurementRepository,
    StationLookup,
)


def _to_utc(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


class MeasurementService:
    def __init__(
        self,
        measurements: MeasurementRepository,
        stations: StationLookup,
    ) -> None:
        self._measurements = measurements
        self._stations = stations

    def create(self, data: MeasurementCreate) -> Measurement:
        station = self._require_active_station(data.station_id)
        self._ensure_rules(data.pollutant, data.value, data.unit)

        measurement = Measurement(
            id=uuid4(),
            station_id=station.id,
            pollutant=data.pollutant,
            value=data.value,
            unit=data.unit,
            measured_at=data.measured_at,
            created_at=datetime.now(timezone.utc),
        )
        return self._measurements.add(measurement)

    def list_measurements(
        self,
        *,
        station_id: UUID | None,
        pollutant: Pollutant | None,
        date_from: datetime | None,
        date_to: datetime | None,
        page: int,
        size: int,
    ) -> tuple[list[Measurement], int]:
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

        return self._measurements.list_all(
            station_id=station_id,
            pollutant=pollutant,
            date_from=normalized_from,
            date_to=normalized_to,
            offset=(page - 1) * size,
            limit=size,
        )

    def update(
        self,
        measurement_id: UUID,
        data: MeasurementUpdate,
    ) -> Measurement:
        current = self._measurements.get_by_id(measurement_id)
        if current is None:
            raise MeasurementNotFoundError()

        new_value = data.value if data.value is not None else current.value
        new_unit = data.unit if data.unit is not None else current.unit
        new_measured_at = (
            data.measured_at
            if data.measured_at is not None
            else current.measured_at
        )
        self._ensure_rules(current.pollutant, new_value, new_unit)

        return self._measurements.save(
            replace(
                current,
                value=new_value,
                unit=new_unit,
                measured_at=new_measured_at,
            )
        )

    def delete(self, measurement_id: UUID) -> None:
        if not self._measurements.delete(measurement_id):
            raise MeasurementNotFoundError()

    def import_csv(self, content: bytes) -> ImportResult:
        # Soporte .xlsx: convertir a CSV para reutilizar el parser existente
        if content[:2] == b"PK":
            import io as _io
            import pandas as pd  # type: ignore
            df = pd.read_excel(_io.BytesIO(content), engine="openpyxl")
            content = df.to_csv(index=False).encode("utf-8")
        valid_rows, errors = parse_measurement_csv(content, self._stations)
        now = datetime.now(timezone.utc)
        measurements = [
            Measurement(
                id=uuid4(),
                station_id=row.station_id,
                pollutant=row.pollutant,
                value=row.value,
                unit=row.unit,
                measured_at=row.measured_at,
                created_at=now,
            )
            for row in valid_rows
        ]
        inserted = (
            self._measurements.add_many(measurements) if measurements else 0
        )
        return ImportResult(inserted=inserted, errors=errors)

    def _require_active_station(self, station_id: UUID) -> StationRef:
        station = self._stations.find_by_id(station_id)
        if station is None:
            raise StationNotFoundError()
        if not station.is_active:
            raise StationInactiveError()
        return station

    @staticmethod
    def _ensure_rules(pollutant: Pollutant, value: float, unit: Unit) -> None:
        unit_error = validate_unit(pollutant, unit)
        if unit_error:
            raise InvalidMeasurementError(unit_error, fields={"unit": unit_error})
        value_error = validate_value(pollutant, value)
        if value_error:
            raise InvalidMeasurementError(
                value_error,
                fields={"value": value_error},
            )
