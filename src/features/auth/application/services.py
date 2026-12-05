"""Casos de uso de autenticacion."""
from __future__ import annotations

from datetime import datetime, timezone
from uuid import UUID, uuid4

from src.core.security import create_access_token, hash_password, verify_password
from src.features.auth.domain.entities import Role, User
from src.features.auth.domain.errors import (
    EmailAlreadyRegisteredError,
    InactiveUserError,
    InvalidCredentialsError,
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
