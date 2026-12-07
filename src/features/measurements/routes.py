"""Endpoints del feature measurements (solo transporte HTTP)."""
from __future__ import annotations

from datetime import datetime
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

from src.core.deps import PaginationParams
from src.core.schemas import ImportResult
from src.core.file_validation import validate_import_file
from src.features.auth.dependencies import get_current_user, require_roles
from src.features.auth.domain.entities import Role, User
from src.features.measurements.application.schemas import (
    MeasurementCreate,
    MeasurementPage,
    MeasurementResponse,
    MeasurementUpdate,
)
from src.features.measurements.application.services import MeasurementService
from src.features.measurements.dependencies import get_measurement_service
from src.features.measurements.domain.pollutants import Pollutant

router = APIRouter(prefix="/measurements", tags=["Mediciones"])

admin_or_tecnico = require_roles(Role.ADMIN, Role.TECNICO)
admin_only = require_roles(Role.ADMIN)


@router.post(
    "",
    response_model=MeasurementResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Crear medicion",
)
def create_measurement(
    payload: MeasurementCreate,
    service: MeasurementService = Depends(get_measurement_service),
    _: User = Depends(admin_or_tecnico),
) -> MeasurementResponse:
    return MeasurementResponse.model_validate(service.create(payload))


@router.get(
    "",
    response_model=MeasurementPage,
    status_code=status.HTTP_200_OK,
    summary="Listar mediciones (paginado)",
)
def list_measurements(
    station_id: UUID | None = Query(None),
    pollutant: Pollutant | None = Query(None),
    date_from: datetime | None = Query(None, alias="from"),
    date_to: datetime | None = Query(None, alias="to"),
    pagination: PaginationParams = Depends(),
    service: MeasurementService = Depends(get_measurement_service),
    _: User = Depends(get_current_user),
) -> MeasurementPage:
    items, total = service.list_measurements(
        station_id=station_id,
        pollutant=pollutant,
        date_from=date_from,
        date_to=date_to,
        page=pagination.page,
        size=pagination.size,
    )
    return MeasurementPage(
        items=[MeasurementResponse.model_validate(item) for item in items],
        total=total,
        page=pagination.page,
        size=pagination.size,
    )


@router.put(
    "/{measurement_id}",
    response_model=MeasurementResponse,
    status_code=status.HTTP_200_OK,
    summary="Actualizar medicion",
)
def update_measurement(
    measurement_id: UUID,
    payload: MeasurementUpdate,
    service: MeasurementService = Depends(get_measurement_service),
    _: User = Depends(admin_or_tecnico),
) -> MeasurementResponse:
    return MeasurementResponse.model_validate(
        service.update(measurement_id, payload)
    )


@router.delete(
    "/{measurement_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Eliminar medicion",
)
def delete_measurement(
    measurement_id: UUID,
    service: MeasurementService = Depends(get_measurement_service),
    _: User = Depends(admin_only),
) -> Response:
    service.delete(measurement_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/import",
    response_model=ImportResult,
    status_code=status.HTTP_200_OK,
    summary="Importar mediciones desde CSV/XLSX (insercion parcial)",
)
async def import_measurements(
    file: UploadFile = File(
        ...,
        description=(
            "CSV/XLSX: station_code, pollutant, value, unit, measured_at"
        ),
    ),
    service: MeasurementService = Depends(get_measurement_service),
    _: User = Depends(admin_or_tecnico),
) -> ImportResult:
    content = await file.read()
    validate_import_file(file, content)
    return service.import_csv(content)
