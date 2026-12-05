"""Tipos y validaciones compartidas entre features.

Evita duplicar los rangos geograficos del contrato en geography y stations.
"""
from __future__ import annotations

from typing import Annotated

from pydantic import Field

Latitude = Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]
ElevationMeters = Annotated[float, Field(ge=-500, le=9000, allow_inf_nan=False)]
