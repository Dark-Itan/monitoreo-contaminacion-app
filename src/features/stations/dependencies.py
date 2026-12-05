"""Providers de FastAPI para stations."""
from __future__ import annotations

from fastapi import Depends

from src.core.database import UnitOfWork, get_uow
from src.features.stations.application.services import StationService
from src.features.stations.infrastructure.repository import (
    SqlAlchemyStationRepository,
    SqlAlchemyZoneRepository,
)


def get_station_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyStationRepository:
    return SqlAlchemyStationRepository(uow.session)


def get_zone_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyZoneRepository:
    return SqlAlchemyZoneRepository(uow.session)


def get_station_service(
    stations: SqlAlchemyStationRepository = Depends(get_station_repository),
    zones: SqlAlchemyZoneRepository = Depends(get_zone_repository),
) -> StationService:
    return StationService(stations, zones)
