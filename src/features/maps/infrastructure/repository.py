"""Repositorio SQLAlchemy del feature maps."""
from __future__ import annotations

from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.features.maps.domain.entities import StationSample
from src.features.measurements.domain.pollutants import Pollutant
from src.features.measurements.infrastructure.models import MeasurementModel
from src.features.stations.infrastructure.models import StationModel


class SqlAlchemyMapDataRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def station_values(
        self,
        *,
        pollutant: Pollutant,
        day_start: datetime,
        day_end: datetime,
    ) -> list[StationSample]:
        """Devuelve la ultima medicion del dia por estacion.

        Si una estacion tiene varias mediciones del contaminante ese dia, se
        usa la de measured_at mas reciente (desempate por created_at e id).
        """
        row_number = (
            func.row_number()
            .over(
                partition_by=MeasurementModel.station_id,
                order_by=[
                    MeasurementModel.measured_at.desc(),
                    MeasurementModel.created_at.desc(),
                    MeasurementModel.id.desc(),
                ],
            )
            .label("row_number")
        )
        ranked = (
            select(
                MeasurementModel.station_id.label("station_id"),
                MeasurementModel.value.label("value"),
                row_number,
            )
            .where(
                MeasurementModel.pollutant == pollutant.value,
                MeasurementModel.measured_at >= day_start,
                MeasurementModel.measured_at < day_end,
            )
            .subquery()
        )

        statement = (
            select(
                StationModel.id,
                StationModel.name,
                StationModel.lat,
                StationModel.lon,
                ranked.c.value,
            )
            .join(ranked, StationModel.id == ranked.c.station_id)
            .where(ranked.c.row_number == 1)
            .order_by(StationModel.code)
        )
        rows = self._session.execute(statement).all()
        return [
            StationSample(
                id=row.id,
                name=row.name,
                lat=row.lat,
                lon=row.lon,
                value=row.value,
            )
            for row in rows
        ]
