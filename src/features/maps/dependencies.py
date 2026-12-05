"""Providers de FastAPI para maps."""
from __future__ import annotations

from fastapi import Depends

from src.core.database import UnitOfWork, get_uow
from src.features.maps.application.services import HeatmapService
from src.features.maps.infrastructure.repository import (
    SqlAlchemyMapDataRepository,
)


def get_map_data_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyMapDataRepository:
    return SqlAlchemyMapDataRepository(uow.session)


def get_heatmap_service(
    data: SqlAlchemyMapDataRepository = Depends(get_map_data_repository),
) -> HeatmapService:
    return HeatmapService(data)
