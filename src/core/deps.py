"""Dependencias compartidas por los routers."""
from __future__ import annotations

from fastapi import Query


class PaginationParams:
    """Paginacion estandar: page >= 1, size entre 1 y 200."""

    def __init__(
        self,
        page: int = Query(1, ge=1, description="Pagina (1-based)"),
        size: int = Query(50, ge=1, le=200, description="Registros por pagina"),
    ) -> None:
        self.page = page
        self.size = size

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.size

    @property
    def limit(self) -> int:
        return self.size
