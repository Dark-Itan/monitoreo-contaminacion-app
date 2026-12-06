"""Inserta datos de demostracion en la base configurada (local o produccion).

Uso:
    py -m scripts.seed_production
    py -m scripts.seed_production --days 45
    py -m scripts.seed_production --dry-run

Recomendado para produccion (inyecta las variables de Railway):
    railway run --service api-aeris py -m scripts.seed_production

El script es idempotente: usa UUID deterministas y omite las filas que ya
existen, por lo que se puede ejecutar varias veces sin duplicar datos.

Datos que crea:
- 3 estaciones de Tuxtla Gutierrez, Chiapas (ST001, ST002, ST003).
- Mediciones PM2.5 y PM10 del 2020-12-04 (fecha por defecto del heatmap).
- Mediciones diarias de PM2.5/PM10 para los ultimos N dias (analitica).
- Meteorologia del 2020-12-04 y de los ultimos N dias.
"""
from __future__ import annotations

import argparse
import math
from datetime import datetime, timedelta, timezone
from uuid import NAMESPACE_URL, UUID, uuid5

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.core.database import SessionLocal

# Importar el modelo de geografia registra geo_polygons en el metadata, que es
# referenciado por stations.zone_id. Sin este import, SQLAlchemy no resuelve la
# FK al hacer flush desde un script aislado.
from src.features.geography.infrastructure.models import GeoPolygonModel  # noqa: F401
from src.features.measurements.domain.pollutants import Pollutant, Unit
from src.features.measurements.infrastructure.models import MeasurementModel
from src.features.meteorology.infrastructure.models import MeteoModel
from src.features.stations.infrastructure.models import StationModel

DEMO_DAY = datetime(2020, 12, 4, 12, 0, tzinfo=timezone.utc)

STATIONS: list[dict[str, object]] = [
    {
        "code": "ST001",
        "name": "Estacion Centro",
        "description": "Estacion urbana en el centro de Tuxtla Gutierrez.",
        "lat": 16.7538,
        "lon": -93.1156,
        "elevation_m": 522.0,
        "pm25": 20.0,
        "pm10": 35.0,
    },
    {
        "code": "ST002",
        "name": "Estacion Norte",
        "description": "Estacion en la zona norte, cerca del bulevar principal.",
        "lat": 16.7806,
        "lon": -93.1036,
        "elevation_m": 560.0,
        "pm25": 45.0,
        "pm10": 70.0,
    },
    {
        "code": "ST003",
        "name": "Estacion Sur",
        "description": "Estacion en la zona sur, proxima a la salida a Chiapa de Corzo.",
        "lat": 16.7250,
        "lon": -93.1200,
        "elevation_m": 510.0,
        "pm25": 80.0,
        "pm10": 120.0,
    },
]

UNIT_UG_M3 = Unit.MICROGRAMS_PER_CUBIC_METER.value


def _seed_id(key: str) -> UUID:
    return uuid5(NAMESPACE_URL, f"aeris-seed:{key}")


def _ensure_station(session: Session, data: dict[str, object]) -> StationModel:
    code = str(data["code"])
    station = session.scalar(
        select(StationModel).where(StationModel.code == code)
    )
    if station is not None:
        return station

    station = StationModel(
        id=_seed_id(f"station:{code}"),
        code=code,
        name=str(data["name"]),
        description=str(data["description"]),
        lat=float(data["lat"]),
        lon=float(data["lon"]),
        elevation_m=float(data["elevation_m"]),
        is_active=True,
    )
    session.add(station)
    session.flush()
    print(f"  + estacion {code} ({station.name})")
    return station


def _add_measurement(
    session: Session,
    *,
    station: StationModel,
    pollutant: Pollutant,
    value: float,
    measured_at: datetime,
) -> bool:
    key = f"{station.code}:{pollutant.value}:{measured_at.isoformat()}"
    measurement_id = _seed_id(f"measurement:{key}")
    if session.get(MeasurementModel, measurement_id) is not None:
        return False

    session.add(
        MeasurementModel(
            id=measurement_id,
            station_id=station.id,
            pollutant=pollutant.value,
            value=round(float(value), 2),
            unit=UNIT_UG_M3,
            measured_at=measured_at,
        )
    )
    return True


def _add_meteo(
    session: Session,
    *,
    station: StationModel,
    temperature_c: float,
    wind_speed_ms: float,
    wind_direction_deg: float,
    recorded_at: datetime,
) -> bool:
    key = f"{station.code}:{recorded_at.isoformat()}"
    meteo_id = _seed_id(f"meteo:{key}")
    if session.get(MeteoModel, meteo_id) is not None:
        return False

    session.add(
        MeteoModel(
            id=meteo_id,
            station_id=station.id,
            temperature_c=round(float(temperature_c), 2),
            wind_speed_ms=round(float(wind_speed_ms), 2),
            wind_direction_deg=round(float(wind_direction_deg), 2),
            recorded_at=recorded_at,
        )
    )
    return True


def _station_value(base: float, day_offset: int, station_index: int) -> float:
    """Valor variable pero reproducible para que el heatmap tenga contraste."""
    wave = math.sin((day_offset + station_index) / 3.0)
    return max(2.0, round(base + 18.0 * wave + (day_offset % 7) * 2.0, 2))


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Inserta datos de demostracion para Aeris"
    )
    parser.add_argument(
        "--days",
        type=int,
        default=30,
        help="Dias recientes de mediciones y meteorologia (default: 30)",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Muestra lo que haria sin hacer commit",
    )
    args = parser.parse_args(argv)
    if args.days < 1:
        parser.error("--days debe ser mayor que 0")

    now = datetime.now(timezone.utc)
    measurements_added = 0
    meteos_added = 0

    with SessionLocal() as session:
        stations: list[StationModel] = []
        for data in STATIONS:
            stations.append(_ensure_station(session, data))

        # --- Fecha por defecto del heatmap: 2020-12-04 ---
        print("Sembrando mediciones de 2020-12-04...")
        for index, station in enumerate(stations):
            base_pm25 = float(STATIONS[index]["pm25"])
            base_pm10 = float(STATIONS[index]["pm10"])
            for hour, factor in ((8, 0.8), (12, 1.0), (16, 1.15)):
                measured_at = DEMO_DAY.replace(hour=hour)
                if _add_measurement(
                    session,
                    station=station,
                    pollutant=Pollutant.PM25,
                    value=base_pm25 * factor,
                    measured_at=measured_at,
                ):
                    measurements_added += 1
                if _add_measurement(
                    session,
                    station=station,
                    pollutant=Pollutant.PM10,
                    value=base_pm10 * factor,
                    measured_at=measured_at,
                ):
                    measurements_added += 1

            if _add_meteo(
                session,
                station=station,
                temperature_c=24.0 + index * 1.5,
                wind_speed_ms=2.0 + index * 0.7,
                wind_direction_deg=(45.0 + index * 90.0) % 360.0,
                recorded_at=DEMO_DAY.replace(hour=15),
            ):
                meteos_added += 1

        # --- Datos recientes para analitica (ultimos N dias) ---
        print(f"Sembrando mediciones de los ultimos {args.days} dias...")
        for offset in range(args.days):
            measured_at = (now - timedelta(days=offset)).replace(
                minute=0, second=0, microsecond=0
            )
            recorded_at = measured_at.replace(hour=15)
            for index, station in enumerate(stations):
                pm25 = _station_value(
                    float(STATIONS[index]["pm25"]), offset, index
                )
                pm10 = _station_value(
                    float(STATIONS[index]["pm10"]), offset, index
                )
                if _add_measurement(
                    session,
                    station=station,
                    pollutant=Pollutant.PM25,
                    value=pm25,
                    measured_at=measured_at,
                ):
                    measurements_added += 1
                if _add_measurement(
                    session,
                    station=station,
                    pollutant=Pollutant.PM10,
                    value=pm10,
                    measured_at=measured_at,
                ):
                    measurements_added += 1

                if _add_meteo(
                    session,
                    station=station,
                    temperature_c=23.0 + 3.0 * math.sin((offset + index) / 5.0),
                    wind_speed_ms=1.5 + (offset % 5) * 0.6,
                    wind_direction_deg=(30.0 + offset * 12.0 + index * 90.0)
                    % 360.0,
                    recorded_at=recorded_at,
                ):
                    meteos_added += 1

        if args.dry_run:
            session.rollback()
            print(
                "Dry-run: "
                f"{measurements_added} mediciones y {meteos_added} registros "
                "meteorologicos listos (sin commit)."
            )
            return 0

        session.commit()
        print(
            "Listo: "
            f"{len(stations)} estaciones, "
            f"{measurements_added} mediciones nuevas, "
            f"{meteos_added} registros meteorologicos nuevos."
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
