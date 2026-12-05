"""Puertos de salida del feature maps."""
from __future__ import annotations

from datetime import datetime
from typing import Protocol

from src.features.maps.domain.entities import StationSample
from src.features.measurements.domain.pollutants import Pollutant


class MapDataRepository(Protocol):
    def station_values(
        self,
        *,
        pollutant: Pollutant,
        day_start: datetime,
        day_end: datetime,
    ) -> list[StationSample]:
        """Ultima medicion del dia por estacion (una fila por estacion)."""
        ...
