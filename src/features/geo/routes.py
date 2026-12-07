"""Rutas de elevación/terreno (RF-02)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status

from src.features.auth.dependencies import require_roles
from src.features.auth.domain.entities import Role, User
from src.features.geo.application.schemas import ElevationResponse
from src.features.geo.application.service import get_real_elevation

router = APIRouter(prefix="/geo", tags=["Geografia"])

analista_or_admin = require_roles(Role.ANALISTA, Role.ADMIN)


@router.get(
    "/elevation",
    response_model=ElevationResponse,
    status_code=status.HTTP_200_OK,
    summary="Obtener elevación real del terreno (SRTM 30m)",
    description=(
        "Devuelve una grilla de elevaciones reales obtenidas desde OpenTopoData (SRTM 30m) "
        "para el bounding box indicado. Sin simulación."
    ),
)
def elevation(
    min_lat: float = Query(16.70, description="Latitud mínima (sur)"),
    max_lat: float = Query(16.82, description="Latitud máxima (norte)"),
    min_lon: float = Query(-93.18, description="Longitud mínima (oeste)"),
    max_lon: float = Query(-93.05, description="Longitud máxima (este)"),
    resolution: int = Query(20, ge=2, le=50, description="Tamaño de grilla (N x N)"),
    _: User = Depends(analista_or_admin),
) -> ElevationResponse:
    return get_real_elevation(
        min_lat=min_lat,
        max_lat=max_lat,
        min_lon=min_lon,
        max_lon=max_lon,
        resolution=resolution,
    )
