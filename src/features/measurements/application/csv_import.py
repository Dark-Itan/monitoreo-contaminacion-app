"""Parser de CSV de mediciones con insercion parcial.

Columnas: station_code, pollutant, value, unit, measured_at.
Cada fila invalida se reporta y el resto continua.
"""
from __future__ import annotations

import csv
import io

from pydantic import ValidationError

from src.core.exceptions import BadRequestError
from src.core.schemas import ImportRowError
from src.features.measurements.application.schemas import MeasurementCreate
from src.features.measurements.domain.repositories import StationLookup

REQUIRED_COLUMNS = {"station_code", "pollutant", "value", "unit", "measured_at"}
MAX_FILE_BYTES = 10 * 1024 * 1024


def parse_measurement_csv(
    content: bytes,
    stations: StationLookup,
) -> tuple[list[MeasurementCreate], list[ImportRowError]]:
    if len(content) > MAX_FILE_BYTES:
        raise BadRequestError(
            "El archivo supera el limite de 10 MB",
            code="FILE_TOO_LARGE",
        )

    try:
        text = content.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise BadRequestError(
            "El archivo debe estar codificado en UTF-8",
            code="INVALID_ENCODING",
        ) from exc

    if not text.strip():
        raise BadRequestError("El archivo CSV esta vacio", code="EMPTY_CSV")

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise BadRequestError("El CSV no tiene cabecera", code="INVALID_CSV_HEADER")

    available = {
        column.strip().lower()
        for column in reader.fieldnames
        if column is not None
    }
    missing = REQUIRED_COLUMNS - available
    if missing:
        raise BadRequestError(
            "Faltan columnas obligatorias en el CSV",
            code="INVALID_CSV_HEADER",
            fields={"file": f"Columnas faltantes: {', '.join(sorted(missing))}"},
        )

    valid_rows: list[MeasurementCreate] = []
    errors: list[ImportRowError] = []

    for row_number, raw_row in enumerate(reader, start=2):
        row: dict[str, str | None] = {}
        for key, value in raw_row.items():
            if key is None:
                continue
            row[key.strip().lower()] = value.strip() if isinstance(value, str) else value

        if not any(value for value in row.values()):
            continue

        station_code = (row.get("station_code") or "").strip().upper()
        if not station_code:
            errors.append(
                ImportRowError(row=row_number, reason="station_code: es obligatorio")
            )
            continue

        station = stations.find_by_code(station_code)
        if station is None:
            errors.append(
                ImportRowError(
                    row=row_number,
                    reason=f"station_code: no existe la estacion '{station_code}'",
                )
            )
            continue
        if not station.is_active:
            errors.append(
                ImportRowError(
                    row=row_number,
                    reason=f"station_code: la estacion '{station_code}' esta inactiva",
                )
            )
            continue

        try:
            valid_rows.append(
                MeasurementCreate(
                    station_id=station.id,
                    pollutant=(row.get("pollutant") or "").upper(),
                    value=row.get("value") or "",
                    unit=row.get("unit") or "",
                    measured_at=row.get("measured_at") or "",
                )
            )
        except ValidationError as exc:
            reason = "; ".join(
                f"{'.'.join(str(part) for part in error['loc']) or 'fila'}: "
                f"{error['msg']}"
                for error in exc.errors()
            )
            errors.append(ImportRowError(row=row_number, reason=reason))

    return valid_rows, errors
