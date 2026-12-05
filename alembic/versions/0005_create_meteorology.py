"""create meteorology

Revision ID: 0005_create_meteorology
Revises: 0004_create_measurements
Create Date: 2026-12-05 07:30:00
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0005_create_meteorology"
down_revision: Union[str, None] = "0004_create_measurements"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "meteorology",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("station_id", sa.Uuid(), nullable=False),
        sa.Column("temperature_c", sa.Float(), nullable=False),
        sa.Column("wind_speed_ms", sa.Float(), nullable=False),
        sa.Column("wind_direction_deg", sa.Float(), nullable=False),
        sa.Column("recorded_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_meteorology"),
        sa.ForeignKeyConstraint(
            ["station_id"],
            ["stations.id"],
            name="fk_meteorology_station_id_stations",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "temperature_c >= -50 AND temperature_c <= 60",
            name="ck_meteorology_temperature_range",
        ),
        sa.CheckConstraint(
            "wind_speed_ms >= 0 AND wind_speed_ms <= 100",
            name="ck_meteorology_wind_speed_range",
        ),
        sa.CheckConstraint(
            "wind_direction_deg >= 0 AND wind_direction_deg < 360",
            name="ck_meteorology_wind_direction_range",
        ),
    )
    op.create_index(
        "ix_meteorology_station_recorded_at",
        "meteorology",
        ["station_id", "recorded_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_meteorology_station_recorded_at",
        table_name="meteorology",
    )
    op.drop_table("meteorology")
