"""create stations

Revision ID: 0003_create_stations
Revises: 0002_create_geo
Create Date: 2026-12-05 06:40:00
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0003_create_stations"
down_revision: Union[str, None] = "0002_create_geo"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "stations",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("code", sa.String(length=20), nullable=False),
        sa.Column("description", sa.String(length=500), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column("elevation_m", sa.Float(), nullable=False),
        sa.Column(
            "is_active",
            sa.Boolean(),
            nullable=False,
            server_default=sa.true(),
        ),
        sa.Column("zone_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_stations"),
        sa.ForeignKeyConstraint(
            ["zone_id"],
            ["geo_polygons.id"],
            name="fk_stations_zone_id_geo_polygons",
            ondelete="SET NULL",
        ),
        sa.CheckConstraint(
            "lat >= -90 AND lat <= 90",
            name="ck_stations_lat_range",
        ),
        sa.CheckConstraint(
            "lon >= -180 AND lon <= 180",
            name="ck_stations_lon_range",
        ),
        sa.CheckConstraint(
            "elevation_m >= -500 AND elevation_m <= 9000",
            name="ck_stations_elevation_range",
        ),
    )
    op.create_index("ix_stations_code", "stations", ["code"], unique=True)
    op.create_index("ix_stations_is_active", "stations", ["is_active"])
    op.create_index("ix_stations_zone_id", "stations", ["zone_id"])


def downgrade() -> None:
    op.drop_index("ix_stations_zone_id", table_name="stations")
    op.drop_index("ix_stations_is_active", table_name="stations")
    op.drop_index("ix_stations_code", table_name="stations")
    op.drop_table("stations")
