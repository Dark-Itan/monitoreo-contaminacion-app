"""Repositorios SQLAlchemy del feature stations."""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from src.features.geography.infrastructure.models import GeoPolygonModel
from src.features.stations.domain.entities import Station
from src.features.stations.domain.errors import StationCodeAlreadyExistsError
from src.features.stations.infrastructure.models import StationModel


class SqlAlchemyStationRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def list_all(
        self,
        *,
        is_active: bool | None = None,
        zone_id: UUID | None = None,
    ) -> list[Station]:
        statement = select(StationModel)
        if is_active is not None:
            statement = statement.where(StationModel.is_active == is_active)
        if zone_id is not None:
            statement = statement.where(StationModel.zone_id == zone_id)
        statement = statement.order_by(
            StationModel.created_at, StationModel.name
        )
        rows = self._session.scalars(statement).all()
        return [self._to_entity(row) for row in rows]

    def get_by_id(self, station_id: UUID) -> Station | None:
        row = self._session.get(StationModel, station_id)
        return self._to_entity(row) if row is not None else None

    def get_by_code(self, code: str) -> Station | None:
        row = self._session.scalar(
            select(StationModel).where(
                StationModel.code == code.strip().upper()
            )
        )
        return self._to_entity(row) if row is not None else None

    def add(self, station: Station) -> Station:
        row = self._to_model(station)
        self._session.add(row)
        try:
            self._session.flush()
        except IntegrityError as exc:
            # Traduce la violacion del indice unico a un error de negocio.
            if "code" in str(getattr(exc, "orig", exc)).lower():
                raise StationCodeAlreadyExistsError() from exc
            raise
        return self._to_entity(row)

    def save(self, station: Station) -> Station:
        row = self._session.get(StationModel, station.id)
        if row is None:
            raise LookupError("La estacion ya no existe")
        row.name = station.name
        row.description = station.description
        row.is_active = station.is_active
        self._session.flush()
        return self._to_entity(row)

    def delete(self, station_id: UUID) -> bool:
        row = self._session.get(StationModel, station_id)
        if row is None:
            return False
        self._session.delete(row)
        self._session.flush()
        return True

    @staticmethod
    def _to_model(station: Station) -> StationModel:
        return StationModel(
            id=station.id,
            name=station.name,
            code=station.code,
            description=station.description,
            lat=station.lat,
            lon=station.lon,
            elevation_m=station.elevation_m,
            is_active=station.is_active,
            zone_id=station.zone_id,
            created_at=station.created_at,
        )

    @staticmethod
    def _to_entity(row: StationModel) -> Station:
        return Station(
            id=row.id,
            name=row.name,
            code=row.code,
            description=row.description,
            lat=row.lat,
            lon=row.lon,
            elevation_m=row.elevation_m,
            is_active=row.is_active,
            zone_id=row.zone_id,
            created_at=row.created_at,
        )


class SqlAlchemyZoneRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def exists(self, zone_id: UUID) -> bool:
        return self._session.get(GeoPolygonModel, zone_id) is not None
