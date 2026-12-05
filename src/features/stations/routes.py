"""Endpoints del feature stations (solo transporte HTTP)."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status

from src.features.auth.dependencies import get_current_user, require_roles
from src.features.auth.domain.entities import Role, User
from src.features.stations.application.schemas import (
    StationCreate,
    StationResponse,
    StationToggleResponse,
    StationUpdate,
)
from src.features.stations.application.services import StationService
from src.features.stations.dependencies import get_station_service

router = APIRouter(prefix="/stations", tags=["Estaciones"])

admin_or_tecnico = require_roles(Role.ADMIN, Role.TECNICO)
admin_only = require_roles(Role.ADMIN)


@router.post(
    "",
    response_model=StationResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear estacion",
)
def create_station(
    payload: StationCreate,
    service: StationService = Depends(get_station_service),
    _: User = Depends(admin_or_tecnico),
) -> StationResponse:
    return StationResponse.model_validate(service.create(payload))


@router.get(
    "",
    response_model=list[StationResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar estaciones (filtros opcionales)",
)
def list_stations(
    is_active: bool | None = Query(None, description="Filtrar por estado"),
    zone_id: UUID | None = Query(None, description="Filtrar por zona"),
    service: StationService = Depends(get_station_service),
    _: User = Depends(get_current_user),
) -> list[StationResponse]:
    return [
        StationResponse.model_validate(station)
        for station in service.list_stations(
            is_active=is_active,
            zone_id=zone_id,
        )
    ]


@router.get(
    "/{station_id}",
    response_model=StationResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener estacion por id",
)
def get_station(
    station_id: UUID,
    service: StationService = Depends(get_station_service),
    _: User = Depends(get_current_user),
) -> StationResponse:
    return StationResponse.model_validate(service.get(station_id))


@router.put(
    "/{station_id}",
    response_model=StationResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar nombre, descripcion o estado",
)
def update_station(
    station_id: UUID,
    payload: StationUpdate,
    service: StationService = Depends(get_station_service),
    _: User = Depends(admin_or_tecnico),
) -> StationResponse:
    return StationResponse.model_validate(
        service.update(station_id, payload)
    )


@router.delete(
    "/{station_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar estacion",
)
def delete_station(
    station_id: UUID,
    service: StationService = Depends(get_station_service),
    _: User = Depends(admin_only),
) -> Response:
    service.delete(station_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.patch(
    "/{station_id}/toggle",
    response_model=StationToggleResponse,
    status_code=status.HTTP_200_OK,
    summary="Activar/desactivar estacion",
)
def toggle_station(
    station_id: UUID,
    service: StationService = Depends(get_station_service),
    _: User = Depends(admin_or_tecnico),
) -> StationToggleResponse:
    station = service.toggle(station_id)
    return StationToggleResponse(id=station.id, is_active=station.is_active)
