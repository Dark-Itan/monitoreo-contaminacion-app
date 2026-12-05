"""Endpoints del feature geography (solo transporte HTTP)."""
from __future__ import annotations

from uuid import UUID

from fastapi import (
    APIRouter,
    Depends,
    File,
    Query,
    Response,
    UploadFile,
    status,
)

from src.features.auth.dependencies import get_current_user, require_roles
from src.features.auth.domain.entities import Role, User
from src.features.geography.application.schemas import (
    ElevationGridResponse,
    GeoPointCreate,
    GeoPointResponse,
    GeoPointUpdate,
    GeoPolygonCreate,
    GeoPolygonResponse,
    ImportResult,
    parse_bbox,
)
from src.features.geography.application.services import (
    ElevationService,
    GeoPointService,
    GeoPolygonService,
)
from src.features.geography.dependencies import (
    get_elevation_service,
    get_point_service,
    get_polygon_service,
)

router = APIRouter(prefix="/geo", tags=["Geografia"])

admin_or_tecnico = require_roles(Role.ADMIN, Role.TECNICO)
admin_only = require_roles(Role.ADMIN)


@router.post(
    "/points",
    response_model=GeoPointResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear punto geografico",
)
def create_point(
    payload: GeoPointCreate,
    service: GeoPointService = Depends(get_point_service),
    _: User = Depends(admin_or_tecnico),
) -> GeoPointResponse:
    return GeoPointResponse.model_validate(service.create(payload))


@router.get(
    "/points",
    response_model=list[GeoPointResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar puntos geograficos",
)
def list_points(
    service: GeoPointService = Depends(get_point_service),
    _: User = Depends(get_current_user),
) -> list[GeoPointResponse]:
    return [
        GeoPointResponse.model_validate(point)
        for point in service.list_points()
    ]


@router.put(
    "/points/{point_id}",
    response_model=GeoPointResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar punto geografico",
)
def update_point(
    point_id: UUID,
    payload: GeoPointUpdate,
    service: GeoPointService = Depends(get_point_service),
    _: User = Depends(admin_or_tecnico),
) -> GeoPointResponse:
    return GeoPointResponse.model_validate(service.update(point_id, payload))


@router.delete(
    "/points/{point_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar punto geografico",
)
def delete_point(
    point_id: UUID,
    service: GeoPointService = Depends(get_point_service),
    _: User = Depends(admin_only),
) -> Response:
    service.delete(point_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/polygons",
    response_model=GeoPolygonResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear poligono (cerrado, minimo 3 vertices)",
)
def create_polygon(
    payload: GeoPolygonCreate,
    service: GeoPolygonService = Depends(get_polygon_service),
    _: User = Depends(admin_only),
) -> GeoPolygonResponse:
    polygon = service.create(payload.name, payload.coordinates)
    return GeoPolygonResponse.model_validate(polygon)


@router.get(
    "/polygons",
    response_model=list[GeoPolygonResponse],
    status_code=status.HTTP_200_OK,
    summary="Listar poligonos",
)
def list_polygons(
    service: GeoPolygonService = Depends(get_polygon_service),
    _: User = Depends(get_current_user),
) -> list[GeoPolygonResponse]:
    return [
        GeoPolygonResponse.model_validate(polygon)
        for polygon in service.list_polygons()
    ]


@router.post(
    "/import",
    response_model=ImportResult,
    status_code=status.HTTP_200_OK,
    summary="Importar puntos desde CSV (insercion parcial)",
)
async def import_points(
    file: UploadFile = File(..., description="CSV: name, lat, lon, elevation_m"),
    service: GeoPointService = Depends(get_point_service),
    _: User = Depends(admin_or_tecnico),
) -> ImportResult:
    content = await file.read()
    return service.import_csv(content)


@router.get(
    "/elevation",
    response_model=ElevationGridResponse,
    status_code=status.HTTP_200_OK,
    summary="Grid de elevacion simulado y determinista",
)
def get_elevation(
    bbox: str = Query(
        ...,
        description="lon1,lat1,lon2,lat2",
        examples=["-74.20,4.50,-74.00,4.80"],
    ),
    resolution: int = Query(50, ge=2, le=200, description="Celdas por eje"),
    service: ElevationService = Depends(get_elevation_service),
    _: User = Depends(get_current_user),
) -> ElevationGridResponse:
    return service.generate(parse_bbox(bbox), resolution)
