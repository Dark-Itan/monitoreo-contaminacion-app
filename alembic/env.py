"""Alembic environment.

La URL se obtiene exclusivamente de variables de entorno (DB_HOST,
DB_PORT, DB_USER, DB_PASSWORD, DB_NAME) a traves de src.core.config.
"""
from __future__ import annotations

from logging.config import fileConfig

from alembic import context
from sqlalchemy import engine_from_config, pool

from src.core.config import settings
from src.core.database import Base

# Importar los modelos de cada feature para poblar Base.metadata.
# Se agregan a medida que avanza la implementacion:
from src.features.auth.infrastructure import models as auth_models  # noqa: F401
from src.features.geography.infrastructure import models as geography_models  # noqa: F401
from src.features.stations.infrastructure import models as stations_models  # noqa: F401
from src.features.measurements.infrastructure import models as measurements_models  # noqa: F401
from src.features.meteorology.infrastructure import models as meteorology_models  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# configparser interpola '%', por eso se escapa en la URL.
config.set_main_option("sqlalchemy.url", settings.database_url.replace("%", "%%"))

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=settings.database_url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    connectable = engine_from_config(
        config.get_section(config.config_ini_section, {}),
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            compare_type=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
