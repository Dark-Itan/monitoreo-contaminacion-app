"""Repositorios SQLAlchemy del feature measurements."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.features.measurements.domain.entities import Measurement, StationRef
from src.features.measurements.domain.pollutants import Pollutant, Unit
from src.features.measurements.infrastructure.models import MeasurementModel
from src.features.stations.infrastructure.models import StationModel


class SqlAlchemyMeasurementRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, measurement: Measurement) -> Measurement:
        row = self._to_model(measurement)
        self._session.add(row)
        self._session.flush()
        return self._to_entity(row)

    def add_many(self, measurements: list[Measurement]) -> int:
        self._session.add_all(
            [self._to_model(measurement) for measurement in measurements]
        )
        self._session.flush()
        return len(measurements)

    def get_by_id(self, measurement_id: UUID) -> Measurement | None:
        row = self._session.get(MeasurementModel, measurement_id)
        return self._to_entity(row) if row is not None else None

    def list_all(
        self,
        *,
        station_id: UUID | None,
        pollutant: Pollutant | None,
        date_from: datetime | None,
        date_to: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[Measurement], int]:
        filters = []
        if station_id is not None:
            filters.append(MeasurementModel.station_id == station_id)
        if pollutant is not None:
            filters.append(MeasurementModel.pollutant == pollutant.value)
        if date_from is not None:
            filters.append(MeasurementModel.measured_at >= date_from)
        if date_to is not None:
            filters.append(MeasurementModel.measured_at <= date_to)

        total = self._session.scalar(
            select(func.count())
            .select_from(MeasurementModel)
            .where(*filters)
        )
        rows = self._session.scalars(
            select(MeasurementModel)
            .where(*filters)
            .order_by(
                MeasurementModel.measured_at.desc(),
                MeasurementModel.created_at.desc(),
            )
            .offset(offset)
            .limit(limit)
        ).all()
        return [self._to_entity(row) for row in rows], int(total or 0)

    def save(self, measurement: Measurement) -> Measurement:
        row = self._session.get(MeasurementModel, measurement.id)
        if row is None:
            raise LookupError("La medicion ya no existe")
        row.value = measurement.value
        row.unit = measurement.unit.value
        row.measured_at = measurement.measured_at
        self._session.flush()
        return self._to_entity(row)

    def delete(self, measurement_id: UUID) -> bool:
        row = self._session.get(MeasurementModel, measurement_id)
        if row is None:
            return False
        self._session.delete(row)
        self._session.flush()
        return True

    @staticmethod
    def _to_model(measurement: Measurement) -> MeasurementModel:
        return MeasurementModel(
            id=measurement.id,
            station_id=measurement.station_id,
            pollutant=measurement.pollutant.value,
            value=measurement.value,
            unit=measurement.unit.value,
            measured_at=measurement.measured_at,
            created_at=measurement.created_at,
        )

    @staticmethod
    def _to_entity(row: MeasurementModel) -> Measurement:
        return Measurement(
            id=row.id,
            station_id=row.station_id,
            pollutant=Pollutant(row.pollutant),
            value=row.value,
            unit=Unit(row.unit),
            measured_at=row.measured_at,
            created_at=row.created_at,
        )


class SqlAlchemyStationLookup:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_by_id(self, station_id: UUID) -> StationRef | None:
        row = self._session.get(StationModel, station_id)
        return self._to_ref(row) if row is not None else None

    def find_by_code(self, code: str) -> StationRef | None:
        row = self._session.scalar(
            select(StationModel).where(
                StationModel.code == code.strip().upper()
            )
        )
        return self._to_ref(row) if row is not None else None

    @staticmethod
    def _to_ref(row: StationModel) -> StationRef:
        return StationRef(id=row.id, code=row.code, is_active=row.is_active)
