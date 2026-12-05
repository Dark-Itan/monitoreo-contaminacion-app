"""Reglas puras de contaminantes, unidades y rangos (configurables aqui)."""
from __future__ import annotations

from dataclasses import dataclass
from enum import Enum


class Pollutant(str, Enum):
    PM25 = "PM25"
    PM10 = "PM10"
    NO2 = "NO2"
    SO2 = "SO2"
    CO = "CO"
    O3 = "O3"


class Unit(str, Enum):
    MICROGRAMS_PER_CUBIC_METER = "µg/m³"
    PPM = "ppm"


@dataclass(frozen=True, slots=True)
class MeasurementRange:
    minimum: float
    maximum: float


# Rangos por defecto del contrato. Centralizados para poder ajustarlos.
DEFAULT_RANGES: dict[Pollutant, MeasurementRange] = {
    Pollutant.PM25: MeasurementRange(0.0, 2000.0),
    Pollutant.PM10: MeasurementRange(0.0, 2000.0),
    Pollutant.NO2: MeasurementRange(0.0, 2000.0),
    Pollutant.SO2: MeasurementRange(0.0, 2000.0),
    Pollutant.O3: MeasurementRange(0.0, 2000.0),
    Pollutant.CO: MeasurementRange(0.0, 100.0),
}

EXPECTED_UNITS: dict[Pollutant, Unit] = {
    Pollutant.PM25: Unit.MICROGRAMS_PER_CUBIC_METER,
    Pollutant.PM10: Unit.MICROGRAMS_PER_CUBIC_METER,
    Pollutant.NO2: Unit.MICROGRAMS_PER_CUBIC_METER,
    Pollutant.SO2: Unit.MICROGRAMS_PER_CUBIC_METER,
    Pollutant.O3: Unit.MICROGRAMS_PER_CUBIC_METER,
    Pollutant.CO: Unit.PPM,
}


def expected_unit(pollutant: Pollutant) -> Unit:
    return EXPECTED_UNITS[pollutant]


def value_range(pollutant: Pollutant) -> MeasurementRange:
    return DEFAULT_RANGES[pollutant]


def validate_value(pollutant: Pollutant, value: float) -> str | None:
    """Devuelve un mensaje de error o None si el valor es valido."""
    limits = value_range(pollutant)
    if value < limits.minimum or value > limits.maximum:
        return (
            f"El valor para {pollutant.value} debe estar entre "
            f"{limits.minimum:g} y {limits.maximum:g} "
            f"{expected_unit(pollutant).value}"
        )
    return None


def validate_unit(pollutant: Pollutant, unit: Unit) -> str | None:
    expected = expected_unit(pollutant)
    if unit is not expected:
        return (
            f"El contaminante {pollutant.value} requiere la unidad "
            f"{expected.value}"
        )
    return None
