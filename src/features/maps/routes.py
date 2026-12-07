"""Endpoints del feature maps (solo transporte HTTP)."""
from __future__ import annotations

from datetime import date as date_type

from fastapi import APIRouter, Body, Depends, Query, status
from fastapi.responses import Response

from src.core.pdf import html_to_pdf
from src.features.auth.dependencies import get_current_user, require_roles
from src.features.auth.domain.entities import Role, User
from src.features.maps.application.report import render_heatmap_html
from src.features.maps.application.schemas import (
    CriticalZoneResponse,
    CriticalZonesResponse,
    HeatmapBounds,
    HeatmapExportRequest,
    HeatmapResponse,
    HeatmapStation,
)
from src.features.maps.application.services import HeatmapService
from src.features.maps.dependencies import get_heatmap_service
from src.features.maps.domain.entities import InterpolationMethod
from src.features.measurements.domain.pollutants import Pollutant

router = APIRouter(prefix="/maps", tags=["Mapas"])

analista_or_admin = require_roles(Role.ANALISTA, Role.ADMIN)


@router.get(
    "/heatmap",
    response_model=HeatmapResponse,
    status_code=status.HTTP_200_OK,
    summary="Heatmap interpolado (IDW/Kriging)",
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
    hour: int | None = Query(None, ge=0, le=23, description="Hora UTC (0-23)"),
    service: HeatmapService = Depends(get_heatmap_service),
    _: User = Depends(get_current_user),
) -> HeatmapResponse:
    heatmap = service.build_heatmap(
        pollutant=pollutant,
        day=date_value,
        method=method,
        resolution=resolution,
        hour=hour,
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
    method: InterpolationMethod = Query(
        InterpolationMethod.IDW,
        description="Metodo de interpolacion",
    ),
    hour: int | None = Query(None, ge=0, le=23, description="Hora UTC (0-23)"),
    service: HeatmapService = Depends(get_heatmap_service),
    _: User = Depends(get_current_user),
) -> CriticalZonesResponse:
    zones = service.critical_zones(
        pollutant=pollutant,
        day=date_value,
        threshold=threshold,
        method=method,
        hour=hour,
    )
    return CriticalZonesResponse(
        zones=[
            CriticalZoneResponse.model_validate(zone) for zone in zones
        ]
    )


@router.get(
    "/export",
    status_code=status.HTTP_200_OK,
    summary="Exportar heatmap como PDF",
    responses={
        200: {"content": {"application/pdf": {}}},
        503: {"description": "Generador PDF no disponible"},
    },
)
def export_heatmap(
    pollutant: Pollutant = Query(..., description="Contaminante"),
    date_value: date_type = Query(
        ...,
        alias="date",
        description="Fecha UTC en formato YYYY-MM-DD",
    ),
    format: str = Query("pdf", description="Formato de salida (pdf)"),
    method: InterpolationMethod = Query(
        InterpolationMethod.IDW,
        description="Metodo de interpolacion",
    ),
    resolution: int = Query(50, ge=2, le=200, description="Celdas por eje"),
    hour: int | None = Query(None, ge=0, le=23, description="Hora UTC (0-23)"),
    service: HeatmapService = Depends(get_heatmap_service),
    _: User = Depends(analista_or_admin),
) -> Response:
    if format.lower() != "pdf":
        from src.core.exceptions import BadRequestError

        raise BadRequestError(
            "Solo se soporta format=pdf",
            fields={"format": "Use pdf"},
        )

    heatmap = service.build_heatmap(
        pollutant=pollutant,
        day=date_value,
        method=method,
        resolution=resolution,
        hour=hour,
    )
    pdf_bytes = html_to_pdf(
        render_heatmap_html(heatmap, date_label=date_value.isoformat())
    )
    filename = f"heatmap-{pollutant.value.lower()}-{date_value.isoformat()}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )


@router.post(
    "/export",
    status_code=status.HTTP_200_OK,
    summary="Exportar heatmap como PDF (con captura del mapa)",
    responses={
        200: {"content": {"application/pdf": {}}},
        503: {"description": "Generador PDF no disponible"},
    },
)
def export_heatmap_with_capture(
    payload: HeatmapExportRequest = Body(...),
    service: HeatmapService = Depends(get_heatmap_service),
    _: User = Depends(analista_or_admin),
) -> Response:
    try:
        date_value = date_type.fromisoformat(payload.date)
    except ValueError as exc:
        from src.core.exceptions import BadRequestError

        raise BadRequestError(
            "Fecha inválida",
            fields={"date": "Use formato YYYY-MM-DD"},
        ) from exc

    heatmap = service.build_heatmap(
        pollutant=payload.pollutant,
        day=date_value,
        method=payload.method,
        resolution=payload.resolution,
        hour=payload.hour,
    )
    pdf_bytes = html_to_pdf(
        render_heatmap_html(
            heatmap,
            date_label=date_value.isoformat(),
            captured_image_base64=payload.image_base64,
        )
    )
    filename = f"heatmap-{payload.pollutant.value.lower()}-{date_value.isoformat()}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
