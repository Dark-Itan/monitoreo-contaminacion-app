"""Endpoints del feature analytics (solo transporte HTTP)."""
from __future__ import annotations

from datetime import date as date_type
from datetime import datetime
from uuid import UUID

from fastapi import APIRouter, Depends, Query, status
from fastapi.responses import Response

from src.core.pdf import html_to_pdf
from src.features.analytics.application.report import render_report_html
from src.features.analytics.application.schemas import (
    ComparisonResponse,
    SeriesPointResponse,
    SeriesResponse,
)
from src.features.analytics.application.services import AnalyticsService
from src.features.analytics.dependencies import get_analytics_service
from src.features.analytics.domain.entities import Granularity
from src.features.auth.dependencies import require_roles
from src.features.auth.domain.entities import Role, User
from src.features.measurements.domain.pollutants import Pollutant

router = APIRouter(prefix="/analytics", tags=["Analitica"])

analista_or_admin = require_roles(Role.ANALISTA, Role.ADMIN)


@router.get(
    "/series",
    response_model=SeriesResponse,
    status_code=status.HTTP_200_OK,
    summary="Serie temporal agregada por contaminante",
)
def get_series(
    station_id: UUID | None = Query(None),
    pollutant: Pollutant = Query(...),
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    granularity: Granularity = Query(Granularity.DAY),
    service: AnalyticsService = Depends(get_analytics_service),
    _: User = Depends(analista_or_admin),
) -> SeriesResponse:
    points = service.series(
        station_id=station_id,
        pollutant=pollutant,
        date_from=date_from,
        date_to=date_to,
        granularity=granularity,
    )
    return SeriesResponse(
        points=[SeriesPointResponse.model_validate(point) for point in points]
    )


@router.get(
    "/compare",
    response_model=ComparisonResponse,
    status_code=status.HTTP_200_OK,
    summary="Comparativa entre dos fechas",
)
def compare(
    pollutant: Pollutant = Query(...),
    date1: date_type = Query(..., description="Fecha 1 (YYYY-MM-DD)"),
    date2: date_type = Query(..., description="Fecha 2 (YYYY-MM-DD)"),
    service: AnalyticsService = Depends(get_analytics_service),
    _: User = Depends(analista_or_admin),
) -> ComparisonResponse:
    return ComparisonResponse.model_validate(
        service.compare(pollutant=pollutant, date1=date1, date2=date2)
    )


@router.get(
    "/report",
    status_code=status.HTTP_200_OK,
    summary="Reporte PDF de mediciones",
    responses={
        200: {"content": {"application/pdf": {}}},
        503: {"description": "Generador PDF no disponible"},
    },
)
def report(
    pollutant: Pollutant = Query(...),
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    format: str = Query("pdf", description="Formato de salida (pdf)"),
    service: AnalyticsService = Depends(get_analytics_service),
    _: User = Depends(analista_or_admin),
) -> Response:
    if format.lower() != "pdf":
        from src.core.exceptions import BadRequestError

        raise BadRequestError(
            "Solo se soporta format=pdf",
            fields={"format": "Use pdf"},
        )
    data = service.report_data(
        pollutant=pollutant, date_from=date_from, date_to=date_to
    )
    pdf_bytes = html_to_pdf(render_report_html(data))
    filename = f"reporte-{data.pollutant.value.lower()}.pdf"
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="{filename}"'},
    )
