"""Tipos y validaciones compartidas entre features.

Evita duplicar los rangos geograficos del contrato en geography y stations.
"""
from __future__ import annotations

from typing import Annotated

from pydantic import Field

Latitude = Annotated[float, Field(ge=-90, le=90, allow_inf_nan=False)]
Longitude = Annotated[float, Field(ge=-180, le=180, allow_inf_nan=False)]
ElevationMeters = Annotated[float, Field(ge=-500, le=9000, allow_inf_nan=False)]

# Variables meteorologicas (contrato, seccion 7).
TemperatureC = Annotated[float, Field(ge=-50, le=60, allow_inf_nan=False)]
WindSpeedMs = Annotated[float, Field(ge=0, le=100, allow_inf_nan=False)]
# [0, 360): 360 se normaliza a 0 en la brujula, por eso se excluye.
WindDirectionDeg = Annotated[float, Field(ge=0, lt=360, allow_inf_nan=False)]
