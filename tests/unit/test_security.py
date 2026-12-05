"""Tests de validaciones criticas de seguridad y schemas de auth."""
from __future__ import annotations

from datetime import timedelta

import pytest
from pydantic import ValidationError

from src.core.exceptions import UnauthorizedError
from src.core.security import (
    create_access_token,
    decode_access_token,
    hash_password,
    verify_password,
)
from src.features.auth.application.schemas import RegisterRequest
from src.features.auth.domain.entities import Role


def test_bcrypt_hash_and_verify() -> None:
    password_hash = hash_password("Secreta123!")
    assert password_hash.startswith("$2b$")
    assert verify_password("Secreta123!", password_hash) is True
    assert verify_password("incorrecta", password_hash) is False


def test_jwt_roundtrip() -> None:
    token = create_access_token("11111111-1111-1111-1111-111111111111", "admin")
    payload = decode_access_token(token)
    assert payload["sub"] == "11111111-1111-1111-1111-111111111111"
    assert payload["role"] == "admin"
    assert payload["type"] == "access"


def test_expired_jwt_is_rejected() -> None:
    token = create_access_token(
        "11111111-1111-1111-1111-111111111111",
        "admin",
        expires_delta=timedelta(seconds=-1),
    )
    with pytest.raises(UnauthorizedError) as exc_info:
        decode_access_token(token)
    assert exc_info.value.code == "TOKEN_EXPIRED"


def test_register_normalizes_email_and_role() -> None:
    data = RegisterRequest(
        email="  Admin@Example.COM ",
        password="Secreta123!",
        full_name="  Administrador  ",
        role=Role.ADMIN,
    )
    assert data.email == "admin@example.com"
    assert data.full_name == "Administrador"
    assert data.role is Role.ADMIN


def test_register_rejects_short_password() -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(
            email="admin@example.com",
            password="corta",
            full_name="Administrador",
            role=Role.ADMIN,
        )


def test_register_rejects_password_over_72_bytes() -> None:
    with pytest.raises(ValidationError):
        RegisterRequest(
            email="admin@example.com",
            password="x" * 73,
            full_name="Administrador",
            role=Role.ADMIN,
        )
