"""Repositorio SQLAlchemy del feature analytics."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from src.features.analytics.domain.entities import (
    Granularity,
    MeasurementRow,
    PeriodStats,
    SeriesPoint,
)
from src.features.measurements.domain.pollutants import Pollutant, Unit
from src.features.measurements.infrastructure.models import MeasurementModel
from src.features.stations.infrastructure.models import StationModel


def _bucket_expression(granularity: Granularity):
    # date_trunc retorna timestamp sin tz; lo normalizamos a UTC al serializar.
    return func.date_trunc(granularity.value, MeasurementModel.measured_at)


class SqlAlchemyAnalyticsRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def series(
        self,
        *,
        station_id: UUID | None,
        pollutant: Pollutant,
        date_from: datetime | None,
        date_to: datetime | None,
        granularity: Granularity,
    ) -> list[SeriesPoint]:
        bucket = _bucket_expression(granularity).label("bucket")
        avg_value = func.avg(MeasurementModel.value)
        min_value = func.min(MeasurementModel.value)
        max_value = func.max(MeasurementModel.value)

        statement = (
            select(
                bucket,
                avg_value.label("avg_value"),
                min_value.label("min_value"),
                max_value.label("max_value"),
            )
            .where(MeasurementModel.pollutant == pollutant.value)
            .group_by(bucket)
            .order_by(bucket)
        )
        if station_id is not None:
            statement = statement.where(MeasurementModel.station_id == station_id)
        if date_from is not None:
            statement = statement.where(MeasurementModel.measured_at >= date_from)
        if date_to is not None:
            statement = statement.where(MeasurementModel.measured_at <= date_to)

        rows = self._session.execute(statement).all()
        points: list[SeriesPoint] = []
        for row in rows:
            timestamp = row.bucket
            if timestamp.tzinfo is None:
                timestamp = timestamp.replace(tzinfo=timezone.utc)
            else:
                timestamp = timestamp.astimezone(timezone.utc)
            avg = round(float(row.avg_value), 6)
            min_v = round(float(row.min_value), 6)
            max_v = round(float(row.max_value), 6)
            points.append(
                SeriesPoint(
                    timestamp=timestamp,
                    value=avg,
                    min=min_v,
                    max=max_v,
                    avg=avg,
                )
            )
        return points

    def day_stats(
        self,
        *,
        pollutant: Pollutant,
        day_start: datetime,
        day_end: datetime,
    ) -> PeriodStats:
        statement = select(
            func.avg(MeasurementModel.value),
            func.min(MeasurementModel.value),
            func.max(MeasurementModel.value),
            func.count(MeasurementModel.id),
        ).where(
            MeasurementModel.pollutant == pollutant.value,
            MeasurementModel.measured_at >= day_start,
            MeasurementModel.measured_at < day_end,
        )
        avg_value, min_value, max_value, count = self._session.execute(
            statement
        ).one()
        return PeriodStats(
            date=day_start.date().isoformat(),
            avg=round(float(avg_value), 6) if avg_value is not None else None,
            min=round(float(min_value), 6) if min_value is not None else None,
            max=round(float(max_value), 6) if max_value is not None else None,
            count=int(count or 0),
        )

    def measurements_for_report(
        self,
        *,
        pollutant: Pollutant,
        date_from: datetime | None,
        date_to: datetime | None,
        limit: int = 500,
    ) -> list[MeasurementRow]:
        statement = (
            select(
                StationModel.name,
                StationModel.code,
                MeasurementModel.pollutant,
                MeasurementModel.value,
                MeasurementModel.unit,
                MeasurementModel.measured_at,
            )
            .join(StationModel, StationModel.id == MeasurementModel.station_id)
            .where(MeasurementModel.pollutant == pollutant.value)
            .order_by(MeasurementModel.measured_at.desc())
            .limit(limit)
        )
        if date_from is not None:
            statement = statement.where(MeasurementModel.measured_at >= date_from)
        if date_to is not None:
            statement = statement.where(MeasurementModel.measured_at <= date_to)

        rows = self._session.execute(statement).all()
        return [
            MeasurementRow(
                station_name=row.name,
                station_code=row.code,
                pollutant=Pollutant(row.pollutant),
                value=float(row.value),
                unit=Unit(row.unit),
                measured_at=row.measured_at,
            )
            for row in rows
        ]
