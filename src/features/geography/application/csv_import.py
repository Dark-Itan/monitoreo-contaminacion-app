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


def _rows_from_content(content: bytes) -> list[dict[str, str | None]]:
    # Soporta CSV (UTF-8) y Excel .xlsx
    if content[:2] == b"PK":
        try:
            import pandas as pd  # type: ignore
            df = pd.read_excel(io.BytesIO(content), engine="openpyxl")
        except Exception as exc:
            raise BadRequestError(
                "No se pudo leer el archivo Excel (.xlsx)",
                code="INVALID_XLSX",
            ) from exc
        df = df.fillna("")
        rows: list[dict[str, str | None]] = []
        for _, r in df.iterrows():
            row: dict[str, str | None] = {}
            for k, v in r.to_dict().items():
                key = str(k).strip().lower()
                row[key] = str(v).strip() if v is not None else ""
            rows.append(row)
        return rows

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

    rows: list[dict[str, str | None]] = []
    for raw_row in reader:
        row: dict[str, str | None] = {}
        for key, value in raw_row.items():
            if key is None:
                continue
            normalized_key = key.strip().lower()
            row[normalized_key] = value.strip() if isinstance(value, str) else value
        rows.append(row)
    return rows


def parse_geo_points_csv(
    content: bytes,
) -> tuple[list[GeoPointCreate], list[ImportRowError]]:
    if len(content) > MAX_FILE_BYTES:
        raise BadRequestError(
            "El archivo supera el limite de 10 MB",
            code="FILE_TOO_LARGE",
        )

    rows = _rows_from_content(content)
    if not rows:
        raise BadRequestError("El archivo no contiene filas", code="EMPTY_CSV")

    # validar columnas para xlsx (csv ya validado)
    if rows:
        available = set(rows[0].keys())
        missing = REQUIRED_COLUMNS - available
        if missing:
            raise BadRequestError(
                "Faltan columnas obligatorias",
                code="INVALID_CSV_HEADER",
                fields={"file": f"Columnas faltantes: {', '.join(sorted(missing))}"},
            )

    valid_rows: list[GeoPointCreate] = []
    errors: list[ImportRowError] = []

    for row_number, row in enumerate(rows, start=2):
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
