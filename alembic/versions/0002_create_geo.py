"""create geo_points and geo_polygons

Revision ID: 0002_create_geo
Revises: 0001_create_users
Create Date: 2026-12-05 06:20:00
"""
from __future__ import annotations

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op

revision: str = "0002_create_geo"
down_revision: Union[str, None] = "0001_create_users"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "geo_points",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("lat", sa.Float(), nullable=False),
        sa.Column("lon", sa.Float(), nullable=False),
        sa.Column("elevation_m", sa.Float(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_geo_points"),
        sa.CheckConstraint(
            "lat >= -90 AND lat <= 90",
            name="ck_geo_points_lat_range",
        ),
        sa.CheckConstraint(
            "lon >= -180 AND lon <= 180",
            name="ck_geo_points_lon_range",
        ),
        sa.CheckConstraint(
            "elevation_m >= -500 AND elevation_m <= 9000",
            name="ck_geo_points_elevation_range",
        ),
    )

    op.create_table(
        "geo_polygons",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("coordinates", sa.JSON(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
        sa.PrimaryKeyConstraint("id", name="pk_geo_polygons"),
    )


def downgrade() -> None:
    op.drop_table("geo_polygons")
    op.drop_table("geo_points")
