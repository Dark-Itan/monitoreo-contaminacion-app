"""Parser de CSV de puntos geograficos.

Procesa fila por fila: una fila invalida se reporta en `errors` y no aborta
la importacion de las demas.
"""
from __future__ import annotations

import csv
import io

from pydantic import ValidationError

from src.core.exceptions import BadRequestError
from src.features.geography.application.schemas import (
    GeoPointCreate,
    ImportRowError,
)

REQUIRED_COLUMNS = {"name", "lat", "lon", "elevation_m"}
MAX_FILE_BYTES = 10 * 1024 * 1024  # 10 MB


def parse_geo_points_csv(
    content: bytes,
) -> tuple[list[GeoPointCreate], list[ImportRowError]]:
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
        raise BadRequestError(
            "El CSV no tiene cabecera",
            code="INVALID_CSV_HEADER",
        )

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

    valid_rows: list[GeoPointCreate] = []
    errors: list[ImportRowError] = []

    for row_number, raw_row in enumerate(reader, start=2):
        row: dict[str, str | None] = {}
        for key, value in raw_row.items():
            if key is None:
                continue
            normalized_key = key.strip().lower()
            row[normalized_key] = value.strip() if isinstance(value, str) else value

        if not any(value for value in row.values()):
            continue

        try:
            valid_rows.append(
                GeoPointCreate(
                    name=row.get("name") or "",
                    lat=row.get("lat") or "",
                    lon=row.get("lon") or "",
                    elevation_m=row.get("elevation_m") or "",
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
