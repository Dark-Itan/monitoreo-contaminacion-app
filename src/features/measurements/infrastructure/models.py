"""Modelo SQLAlchemy de mediciones."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    String,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base
from src.features.measurements.domain.pollutants import Pollutant, Unit

_POLLUTANT_VALUES = ", ".join(f"'{pollutant.value}'" for pollutant in Pollutant)
_UNIT_VALUES = ", ".join(f"'{unit.value}'" for unit in Unit)


class MeasurementModel(Base):
    __tablename__ = "measurements"
    __table_args__ = (
        CheckConstraint("value >= 0", name="value_non_negative"),
        CheckConstraint(
            f"pollutant IN ({_POLLUTANT_VALUES})",
            name="pollutant_valid",
        ),
        CheckConstraint(f"unit IN ({_UNIT_VALUES})", name="unit_valid"),
        Index(
            "ix_measurements_station_pollutant_measured_at",
            "station_id",
            "pollutant",
            "measured_at",
        ),
        Index(
            "ix_measurements_pollutant_measured_at",
            "pollutant",
            "measured_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    station_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("stations.id", ondelete="CASCADE"),
        nullable=False,
    )
    pollutant: Mapped[str] = mapped_column(String(10), nullable=False)
    value: Mapped[float] = mapped_column(Float, nullable=False)
    unit: Mapped[str] = mapped_column(String(16), nullable=False)
    measured_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
