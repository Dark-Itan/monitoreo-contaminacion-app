"""Repositorio SQLAlchemy de usuarios (implementa el puerto del dominio)."""
from __future__ import annotations

from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.features.auth.domain.entities import Role, User
from src.features.auth.infrastructure.models import UserModel


class SqlAlchemyUserRepository:
    def __init__(self, session: Session) -> None:
        self._session = session

    def get_by_email(self, email: str) -> User | None:
        row = self._session.scalar(
            select(UserModel).where(UserModel.email == email.strip().lower())
        )
        return self._to_entity(row) if row is not None else None

    def get_by_id(self, user_id: UUID) -> User | None:
        row = self._session.get(UserModel, user_id)
        return self._to_entity(row) if row is not None else None

    def list_all(self) -> list[User]:
        rows = self._session.scalars(
            select(UserModel).order_by(
                UserModel.created_at.desc(), UserModel.email
            )
        ).all()
        return [self._to_entity(row) for row in rows]

    def add(self, user: User) -> User:
        row = UserModel(
            id=user.id,
            email=user.email,
            password_hash=user.password_hash,
            full_name=user.full_name,
            role=user.role.value,
            is_active=user.is_active,
            created_at=user.created_at,
        )
        self._session.add(row)
        self._session.flush()
        return self._to_entity(row)

    def save(self, user: User) -> User:
        row = self._session.get(UserModel, user.id)
        if row is None:
            return self.add(user)

        row.email = user.email
        row.password_hash = user.password_hash
        row.full_name = user.full_name
        row.role = user.role.value
        row.is_active = user.is_active
        self._session.flush()
        return self._to_entity(row)

    @staticmethod
    def _to_entity(row: UserModel) -> User:
        return User(
            id=row.id,
            email=row.email,
            password_hash=row.password_hash,
            full_name=row.full_name,
            role=Role(row.role),
            is_active=row.is_active,
            created_at=row.created_at,
        )
