"""Casos de uso de autenticacion."""
from __future__ import annotations

from dataclasses import replace
from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.core.security import create_access_token, hash_password, verify_password
from src.features.auth.domain.entities import Role, User
from src.features.auth.domain.errors import (
    CannotModifyOwnAdminError,
    EmailAlreadyRegisteredError,
    InactiveUserError,
    InvalidCredentialsError,
    ManagedUserNotFoundError,
    UserNotFoundError,
)
from src.features.auth.domain.repositories import UserRepository


class AuthService:
    def __init__(self, users: UserRepository) -> None:
        self._users = users

    def login(self, email: str, password: str) -> tuple[str, User]:
        user = self._users.get_by_email(email.strip().lower())
        if user is None or not verify_password(password, user.password_hash):
            raise InvalidCredentialsError()
        if not user.is_active:
            raise InactiveUserError()
        token = create_access_token(subject=str(user.id), role=user.role.value)
        return token, user

    def register(
        self,
        email: str,
        password: str,
        full_name: str,
        role: Role,
    ) -> User:
        normalized_email = email.strip().lower()
        if self._users.get_by_email(normalized_email) is not None:
            raise EmailAlreadyRegisteredError()

        user = User(
            id=uuid4(),
            email=normalized_email,
            password_hash=hash_password(password),
            full_name=full_name.strip(),
            role=role,
            is_active=True,
            created_at=datetime.now(timezone.utc),
        )
        return self._users.add(user)

    def get_user(self, user_id: UUID) -> User:
        user = self._users.get_by_id(user_id)
        if user is None:
            raise UserNotFoundError()
        if not user.is_active:
            raise InactiveUserError()
        return user

    def list_users(self) -> list[User]:
        return self._users.list_all()

    def update_user(
        self,
        user_id: UUID,
        *,
        role: Role | None,
        is_active: bool | None,
        actor_id: UUID,
    ) -> User:
        current = self._users.get_by_id(user_id)
        if current is None:
            raise ManagedUserNotFoundError()

        new_role = role if role is not None else current.role
        new_is_active = is_active if is_active is not None else current.is_active

        # Evita que un admin se deje fuera de la plataforma a si mismo.
        if user_id == actor_id and (
            new_role != Role.ADMIN or not new_is_active
        ):
            raise CannotModifyOwnAdminError()

        return self._users.save(
            replace(current, role=new_role, is_active=new_is_active)
        )
