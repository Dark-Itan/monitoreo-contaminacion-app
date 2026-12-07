"""Endpoints del feature stations (solo transporte HTTP)."""
from __future__ import annotations

from uuid import UUID

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session
from src.core.database import get_db
from src.core.pdf import html_to_pdf
from src.features.measurements.infrastructure.models import MeasurementModel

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


@router.get(
    "/{station_id}/report",
    status_code=status.HTTP_200_OK,
    summary="Reporte PDF de mediciones por estaci?n",
)
def station_report(
    station_id: UUID,
    format: str = Query("pdf", description="Formato (pdf)"),
    service: StationService = Depends(get_station_service),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> Response:
    if format.lower() != "pdf":
        from src.core.exceptions import BadRequestError
        raise BadRequestError("Solo se soporta format=pdf", fields={"format": "Use pdf"})
    station = service.get(station_id)
    rows = (
        db.query(MeasurementModel)
        .filter(MeasurementModel.station_id == station_id)
        .order_by(MeasurementModel.measured_at.desc())
        .limit(200)
        .all()
    )
    trs = "".join(
        f"<tr><td>{m.measured_at}</td><td>{m.pollutant}</td><td>{float(m.value):.2f}</td><td>{m.unit}</td></tr>"
        for m in rows
    ) or "<tr><td colspan='4'>Sin mediciones</td></tr>"
    html = """<!doctype html><html lang='es'><head><meta charset='utf-8'/>
    <style>
      body {{ font-family: 'DejaVu Sans', Arial, sans-serif; color:#1f2937; font-size:11px; margin:20px; }}
      h1 {{ margin:0 0 6px 0; font-size:20px; }}
      .meta {{ color:#475569; margin-bottom:12px; }}
      table {{ width:100%; border-collapse:collapse; }}
      th,td {{ border:1px solid #d1d5db; padding:6px 8px; text-align:left; }}
      th {{ background:#f1f5f9; }}
    </style></head><body>
    <h1>Reporte de estaci?n - {station_name}</h1>
    <div class='meta'>C?digo: {station_code} &middot; Lat: {station_lat} &middot; Lon: {station_lon} &middot; Elevaci?n: {station_elev} m<br/>Mediciones (m?x. 200 m?s recientes)</div>
    <table><thead><tr><th>Fecha</th><th>Contaminante</th><th>Valor</th><th>Unidad</th></tr></thead><tbody>{trs}</tbody></table>
    </body></html>""".format(
        station_name=station.name,
        station_code=station.code,
        station_lat=station.lat,
        station_lon=station.lon,
        station_elev=station.elevation_m,
        trs=trs,
    )
    pdf = html_to_pdf(html)
    filename = f"reporte-estacion-{station.code}.pdf"
    return Response(content=pdf, media_type="application/pdf", headers={"Content-Disposition": f'inline; filename="{filename}"'})
