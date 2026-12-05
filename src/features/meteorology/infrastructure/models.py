"""Modelo SQLAlchemy de meteorologia."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import (
    CheckConstraint,
    DateTime,
    Float,
    ForeignKey,
    Index,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from src.core.database import Base


class MeteoModel(Base):
    __tablename__ = "meteorology"
    __table_args__ = (
        CheckConstraint(
            "temperature_c >= -50 AND temperature_c <= 60",
            name="temperature_range",
        ),
        CheckConstraint(
            "wind_speed_ms >= 0 AND wind_speed_ms <= 100",
            name="wind_speed_range",
        ),
        CheckConstraint(
            "wind_direction_deg >= 0 AND wind_direction_deg < 360",
            name="wind_direction_range",
        ),
        Index(
            "ix_meteorology_station_recorded_at",
            "station_id",
            "recorded_at",
        ),
    )

    id: Mapped[UUID] = mapped_column(Uuid, primary_key=True, default=uuid4)
    station_id: Mapped[UUID] = mapped_column(
        Uuid,
        ForeignKey("stations.id", ondelete="CASCADE"),
        nullable=False,
    )
    temperature_c: Mapped[float] = mapped_column(Float, nullable=False)
    wind_speed_ms: Mapped[float] = mapped_column(Float, nullable=False)
    wind_direction_deg: Mapped[float] = mapped_column(Float, nullable=False)
    recorded_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        default=lambda: datetime.now(timezone.utc),
        server_default=func.now(),
    )
