"""Infraestructura de base de datos: engine, sesiones y Unit of Work.

Se usa SQLAlchemy 2.0 en modo sincrono. El limite transaccional vive aqui:
la dependencia `get_uow` hace commit si el caso de uso termina bien y
rollback si lanza una excepcion. Los routers y servicios no manejan
sesiones directamente.
"""
from __future__ import annotations

from collections.abc import Iterator
from types import TracebackType

from sqlalchemy import MetaData, create_engine, text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from src.core.config import settings

# Convencion de nombres estable para que Alembic genere constraints
# predecibles y las migraciones sean reversibles.
NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class Base(DeclarativeBase):
    metadata = MetaData(naming_convention=NAMING_CONVENTION)


engine = create_engine(
    settings.database_url,
    echo=settings.db_echo,
    pool_pre_ping=True,
    pool_size=5,
    max_overflow=10,
)

SessionLocal = sessionmaker(
    bind=engine,
    class_=Session,
    autoflush=False,
    autocommit=False,
    expire_on_commit=False,
)


class UnitOfWork:
    """Unit of Work ligero sobre una sesion de SQLAlchemy."""

    def __init__(self, session: Session | None = None) -> None:
        self._owns_session = session is None
        self.session: Session = session or SessionLocal()

    def commit(self) -> None:
        self.session.commit()

    def rollback(self) -> None:
        self.session.rollback()

    def close(self) -> None:
        if self._owns_session:
            self.session.close()

    def __enter__(self) -> "UnitOfWork":
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()
        self.close()


def get_db() -> Iterator[Session]:
    """Sesion de solo lectura (healthcheck, scripts)."""
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def get_uow() -> Iterator[UnitOfWork]:
    """Dependencia FastAPI para casos de uso transaccionales."""
    uow = UnitOfWork()
    try:
        yield uow
        uow.commit()
    except Exception:
        uow.rollback()
        raise
    finally:
        uow.close()


def check_database() -> bool:
    """Devuelve True si la base de datos responde."""
    try:
        with engine.connect() as connection:
            connection.execute(text("SELECT 1"))
        return True
    except SQLAlchemyError:
        return False
