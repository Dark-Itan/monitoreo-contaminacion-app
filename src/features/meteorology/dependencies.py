"""Providers de FastAPI para meteorology."""
from __future__ import annotations

from fastapi import Depends

from src.core.database import UnitOfWork, get_uow
from src.features.meteorology.application.services import MeteoService
from src.features.meteorology.infrastructure.repository import (
    SqlAlchemyMeteoRepository,
    SqlAlchemyStationLookup,
)


def get_meteo_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyMeteoRepository:
    return SqlAlchemyMeteoRepository(uow.session)


def get_station_lookup(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyStationLookup:
    return SqlAlchemyStationLookup(uow.session)


def get_meteo_service(
    records: SqlAlchemyMeteoRepository = Depends(get_meteo_repository),
    stations: SqlAlchemyStationLookup = Depends(get_station_lookup),
) -> MeteoService:
    return MeteoService(records, stations)
