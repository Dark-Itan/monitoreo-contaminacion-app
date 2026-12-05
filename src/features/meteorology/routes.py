"""Endpoints del feature meteorology (solo transporte HTTP)."""
from __future__ import annotations

from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status

from src.features.auth.dependencies import get_current_user, require_roles
from src.features.auth.domain.entities import Role, User
from src.features.meteorology.application.schemas import (
    MeteoCreate,
    MeteoResponse,
)
from src.features.meteorology.application.services import MeteoService
from src.features.meteorology.dependencies import get_meteo_service

router = APIRouter(prefix="/meteorology", tags=["Meteorologia"])

admin_or_tecnico = require_roles(Role.ADMIN, Role.TECNICO)


@router.post(
    "",
    response_model=MeteoResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Registrar variables meteorologicas",
)
def create_meteo(
    payload: MeteoCreate,
    service: MeteoService = Depends(get_meteo_service),
    _: User = Depends(admin_or_tecnico),
) -> MeteoResponse:
    return MeteoResponse.model_validate(service.create(payload))


@router.get(
    "",
    response_model=list[MeteoResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar registros meteorologicos",
)
def list_meteo(
    station_id: UUID | None = Query(None),
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    service: MeteoService = Depends(get_meteo_service),
    _: User = Depends(get_current_user),
) -> list[MeteoResponse]:
    return [
        MeteoResponse.model_validate(record)
        for record in service.list_records(
            station_id=station_id,
            date_from=date_from,
            date_to=date_to,
        )
    ]
