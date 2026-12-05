"""Providers de FastAPI para analytics."""
from __future__ import annotations

from fastapi import Depends

from src.core.database import UnitOfWork, get_uow
from src.features.analytics.application.services import AnalyticsService
from src.features.analytics.infrastructure.repository import (
    SqlAlchemyAnalyticsRepository,
)


def get_analytics_repository(
    uow: UnitOfWork = Depends(get_uow),
) -> SqlAlchemyAnalyticsRepository:
    return SqlAlchemyAnalyticsRepository(uow.session)


def get_analytics_service(
    repository: SqlAlchemyAnalyticsRepository = Depends(get_analytics_repository),
) -> AnalyticsService:
    return AnalyticsService(repository)
