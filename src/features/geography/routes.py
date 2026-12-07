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


@router.delete(
    "/polygons/{polygon_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar poligono",
)
def delete_polygon(
    polygon_id: UUID,
    service: GeoPolygonService = Depends(get_polygon_service),
    _: User = Depends(admin_only),
) -> Response:
    service.delete(polygon_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/import",
    response_model=ImportResult,
    status_code=status.HTTP_200_OK,
    summary="Importar puntos desde CSV/XLSX (insercion parcial)",
)
async def import_points(
    file: UploadFile = File(..., description="CSV/XLSX: name, lat, lon, elevation_m"),
    service: GeoPointService = Depends(get_point_service),
    _: User = Depends(admin_or_tecnico),
) -> ImportResult:
    content = await file.read()
    validate_import_file(file, content)
    return service.import_csv(content)


@router.get(
    "/elevation",
    response_model=ElevationGridResponse,
    status_code=status.HTTP_200_OK,
    summary="Grid de elevación real del terreno (SRTM 30m)",
    description=(
        "Devuelve una grilla de elevaciones reales obtenidas desde OpenTopoData (SRTM 30m). "
        "Acepta bbox=lon1,lat1,lon2,lat2 o parámetros min/max lat/lon. Sin simulación."
    ),
)
def get_elevation(
    bbox: str | None = Query(
        None,
        description="lon1,lat1,lon2,lat2 (alternativa a min/max lat/lon)",
        examples=["-93.18,16.70,-93.05,16.82"],
    ),
    min_lat: float | None = Query(None, description="Latitud mínima (sur)"),
    max_lat: float | None = Query(None, description="Latitud máxima (norte)"),
    min_lon: float | None = Query(None, description="Longitud mínima (oeste)"),
    max_lon: float | None = Query(None, description="Longitud máxima (este)"),
    resolution: int = Query(20, ge=2, le=50, description="Celdas por eje (N x N)"),
    service: ElevationService = Depends(get_elevation_service),
    _: User = Depends(get_current_user),
) -> ElevationGridResponse:
    if bbox:
        parsed = parse_bbox(bbox)
        return service.generate(parsed, resolution)

    # Alternativa: min/max lat/lon (usada por frontend RF-02)
    if min_lat is None or max_lat is None or min_lon is None or max_lon is None:
        # Default: Tuxtla Gutiérrez (cubre estaciones demo)
        min_lat, max_lat, min_lon, max_lon = 16.70, 16.82, -93.18, -93.05

    from src.features.geography.application.schemas import BBox

    parsed = BBox(min_lat=min_lat, max_lat=max_lat, min_lon=min_lon, max_lon=max_lon)
    return service.generate(parsed, resolution)
