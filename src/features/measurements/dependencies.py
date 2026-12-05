"""Providers de FastAPI para measurements."""
from __future__ import annotations

from fastapi import Depends

from src.core.database import UnitOfWork, get_uow
from src.features.measurements.application.services import MeasurementService
from src.features.measurements.infrastructure.repository import (
    SqlAlchemyMeasurementRepository,
    SqlAlchemyStationLookup,
)


def get_measurement_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyMeasurementRepository:
    return SqlAlchemyMeasurementRepository(uow.session)


def get_station_lookup(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyStationLookup:
    return SqlAlchemyStationLookup(uow.session)


def get_measurement_service(
    measurements: SqlAlchemyMeasurementRepository = Depends(
        get_measurement_repository
    ),
    stations: SqlAlchemyStationLookup = Depends(get_station_lookup),
) -> MeasurementService:
    return MeasurementService(measurements, stations)
