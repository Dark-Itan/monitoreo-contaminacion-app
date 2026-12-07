from __future__ import annotations

import io
from pathlib import Path

import pandas as pd
from fastapi import UploadFile

from src.core.exceptions import BadRequestError

ALLOWED_EXTENSIONS = {".csv", ".xlsx"}
ALLOWED_MIME_TYPES = {
    "text/csv",
    "application/csv",
    "text/plain",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/octet-stream",
}


def validate_import_file(file: UploadFile, content: bytes) -> str:
    """Valida extensi?n, MIME type y parseabilidad. Devuelve extensi?n normalizada."""
    filename = (file.filename or "").strip()
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise BadRequestError(
            "Formato de archivo no permitido. Usa .csv o .xlsx",
            code="INVALID_FILE_TYPE",
            fields={"file": f"Extensi?n '{ext or '(sin extensi?n)'}' no permitida"},
        )

    content_type = (file.content_type or "").strip().lower()
    if content_type and content_type not in ALLOWED_MIME_TYPES:
        raise BadRequestError(
            "Tipo MIME de archivo no permitido",
            code="INVALID_FILE_TYPE",
            fields={"file": f"MIME '{content_type}' no permitido"},
        )

    if not content:
        raise BadRequestError(
            "El archivo est? vac?o",
            code="EMPTY_FILE",
            fields={"file": "Archivo vac?o"},
        )

    try:
        if ext == ".csv":
            pd.read_csv(io.BytesIO(content), nrows=5)
        else:
            pd.read_excel(io.BytesIO(content), nrows=5, engine="openpyxl")
    except BadRequestError:
        raise
    except Exception as exc:
        raise BadRequestError(
            "El archivo no se pudo leer. Verifica que sea un CSV/XLSX v?lido.",
            code="INVALID_FILE_CONTENT",
            fields={"file": str(exc)[:200]},
        ) from exc

    return ext
