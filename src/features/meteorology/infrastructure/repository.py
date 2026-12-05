"""Repositorios SQLAlchemy del feature meteorology."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.features.meteorology.domain.entities import MeteoRecord, StationRef
from src.features.meteorology.infrastructure.models import MeteoModel
from src.features.stations.infrastructure.models import StationModel


class SqlAlchemyMeteoRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def add(self, record: MeteoRecord) -> MeteoRecord:
        row = self._to_model(record)
        self._session.add(row)
        self._session.flush()
        return self._to_entity(row)

    def list_all(
        self,
        *,
        station_id: UUID | None,
        date_from: datetime | None,
        date_to: datetime | None,
    ) -> list[MeteoRecord]:
        statement = select(MeteoModel)
        if station_id is not None:
            statement = statement.where(MeteoModel.station_id == station_id)
        if date_from is not None:
            statement = statement.where(MeteoModel.recorded_at >= date_from)
        if date_to is not None:
            statement = statement.where(MeteoModel.recorded_at <= date_to)
        statement = statement.order_by(
            MeteoModel.recorded_at.desc(),
            MeteoModel.created_at.desc(),
        )
        rows = self._session.scalars(statement).all()
        return [self._to_entity(row) for row in rows]

    @staticmethod
    def _to_model(record: MeteoRecord) -> MeteoModel:
        return MeteoModel(
            id=record.id,
            station_id=record.station_id,
            temperature_c=record.temperature_c,
            wind_speed_ms=record.wind_speed_ms,
            wind_direction_deg=record.wind_direction_deg,
            recorded_at=record.recorded_at,
            created_at=record.created_at,
        )

    @staticmethod
    def _to_entity(row: MeteoModel) -> MeteoRecord:
        return MeteoRecord(
            id=row.id,
            station_id=row.station_id,
            temperature_c=row.temperature_c,
            wind_speed_ms=row.wind_speed_ms,
            wind_direction_deg=row.wind_direction_deg,
            recorded_at=row.recorded_at,
            created_at=row.created_at,
        )


class SqlAlchemyStationLookup:
    def __init__(self, session: Session) -> None:
        self._session = session

    def find_by_id(self, station_id: UUID) -> StationRef | None:
        row = self._session.get(StationModel, station_id)
        if row is None:
            return None
        return StationRef(id=row.id, code=row.code, is_active=row.is_active)
