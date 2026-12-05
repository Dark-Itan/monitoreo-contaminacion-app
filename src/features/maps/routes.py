"""Endpoints del feature maps (solo transporte HTTP)."""
from __future__ import annotations

from datetime import date as date_type

from fastapi import APIRouter, Depends, Query, status

from src.features.auth.dependencies import get_current_user
from src.features.auth.domain.entities import User
from src.features.maps.application.schemas import (
    CriticalZoneResponse,
    CriticalZonesResponse,
    HeatmapBounds,
    HeatmapResponse,
    HeatmapStation,
)
from src.features.maps.application.services import HeatmapService
from src.features.maps.dependencies import get_heatmap_service
from src.features.maps.domain.entities import InterpolationMethod
from src.features.measurements.domain.pollutants import Pollutant

router = APIRouter(prefix="/maps", tags=["Mapas"])


@router.get(
    "/heatmap",
    response_model=HeatmapResponse,
    status_code=status.HTTP_200_OK,
    summary="Heatmap interpolado (IDW)",
)
def get_heatmap(
    pollutant: Pollutant = Query(..., description="Contaminante"),
    date_value: date_type = Query(
        ...,
        alias="date",
        description="Fecha UTC en formato YYYY-MM-DD",
    ),
    method: InterpolationMethod = Query(
        InterpolationMethod.IDW,
        description="Metodo de interpolacion",
    ),
    resolution: int = Query(50, ge=2, le=200, description="Celdas por eje"),
    service: HeatmapService = Depends(get_heatmap_service),
    _: User = Depends(get_current_user),
) -> HeatmapResponse:
    heatmap = service.build_heatmap(
        pollutant=pollutant,
        day=date_value,
        method=method,
        resolution=resolution,
    )
    return HeatmapResponse(
        pollutant=heatmap.pollutant,
        method=heatmap.method,
        bounds=HeatmapBounds.model_validate(heatmap.bounds),
        grid=heatmap.grid,
        resolution=heatmap.resolution,
        stations=[
            HeatmapStation.model_validate(station)
            for station in heatmap.stations
        ],
        is_interpolated=heatmap.is_interpolated,
        generated_at=heatmap.generated_at,
    )


@router.get(
    "/critical-zones",
    response_model=CriticalZonesResponse,
    status_code=status.HTTP_200_OK,
    summary="Zonas criticas por encima de un umbral",
)
def get_critical_zones(
    pollutant: Pollutant = Query(..., description="Contaminante"),
    date_value: date_type = Query(
        ...,
        alias="date",
        description="Fecha UTC en formato YYYY-MM-DD",
    ),
    threshold: float = Query(..., ge=0, description="Umbral del contaminante"),
    service: HeatmapService = Depends(get_heatmap_service),
    _: User = Depends(get_current_user),
) -> CriticalZonesResponse:
    zones = service.critical_zones(
        pollutant=pollutant,
        day=date_value,
        threshold=threshold,
    )
    return CriticalZonesResponse(
        zones=[
            CriticalZoneResponse.model_validate(zone) for zone in zones
        ]
    )
