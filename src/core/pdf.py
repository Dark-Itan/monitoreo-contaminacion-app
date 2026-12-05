"""Renderizado de PDF con WeasyPrint (import perezoso).

WeasyPrint en Windows requiere el runtime GTK/Pango. Si no esta instalado,
el import falla y se responde 503 PDF_RENDERER_UNAVAILABLE en lugar de
tumbar la aplicacion. En produccion (Linux) funciona sin problemas.
"""
from __future__ import annotations

import logging

from src.core.exceptions import AppError, ServiceUnavailableError

logger = logging.getLogger(__name__)


def html_to_pdf(html: str, *, base_url: str | None = None) -> bytes:
    try:
        from weasyprint import HTML
    except (ImportError, OSError) as exc:
        logger.warning("WeasyPrint no disponible: %s", exc)
        raise ServiceUnavailableError(
            "El generador de PDF no esta disponible en este entorno",
            code="PDF_RENDERER_UNAVAILABLE",
        ) from exc

    try:
        return HTML(string=html, base_url=base_url).write_pdf()
    except Exception as exc:  # error de render, no de instalacion
        logger.exception("Fallo el renderizado del PDF")
        raise AppError(
            "No se pudo generar el PDF",
            code="PDF_RENDER_ERROR",
            status_code=500,
        ) from exc
