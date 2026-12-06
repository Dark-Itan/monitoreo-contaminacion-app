"""Puerto de salida del repositorio de usuarios."""
from __future__ import annotations

from typing import Protocol
from uuid import UUID

from .entities import User


class UserRepository(Protocol):
    def get_by_email(self, email: str) -> User | None: ...

    def get_by_id(self, user_id: UUID) -> User | None: ...

    def list_all(self) -> list[User]: ...

    def add(self, user: User) -> User: ...

    def save(self, user: User) -> User: ...
