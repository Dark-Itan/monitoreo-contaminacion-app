"""create measurements

Revision ID: 0004_create_measurements
Revises: 0003_create_stations
Create Date: 2026-12-05 07:00:00
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0004_create_measurements"
down_revision: Union[str, None] = "0003_create_stations"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "measurements",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("station_id", sa.Uuid(), nullable=False),
        sa.Column("pollutant", sa.String(length=10), nullable=False),
        sa.Column("value", sa.Float(), nullable=False),
        sa.Column("unit", sa.String(length=16), nullable=False),
        sa.Column("measured_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_measurements"),
        sa.ForeignKeyConstraint(
            ["station_id"],
            ["stations.id"],
            name="fk_measurements_station_id_stations",
            ondelete="CASCADE",
        ),
        sa.CheckConstraint(
            "value >= 0",
            name="ck_measurements_value_non_negative",
        ),
        sa.CheckConstraint(
            "pollutant IN ('PM25', 'PM10', 'NO2', 'SO2', 'CO', 'O3')",
            name="ck_measurements_pollutant_valid",
        ),
        sa.CheckConstraint(
            "unit IN ('µg/m³', 'ppm')",
            name="ck_measurements_unit_valid",
        ),
    )
    op.create_index(
        "ix_measurements_station_pollutant_measured_at",
        "measurements",
        ["station_id", "pollutant", "measured_at"],
    )
    op.create_index(
        "ix_measurements_pollutant_measured_at",
        "measurements",
        ["pollutant", "measured_at"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_measurements_pollutant_measured_at",
        table_name="measurements",
    )
    op.drop_index(
        "ix_measurements_station_pollutant_measured_at",
        table_name="measurements",
    )
    op.drop_table("measurements")
