"""Seguridad: hashing de passwords (bcrypt) y JWT (python-jose)."""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from jose import ExpiredSignatureError, JWTError, jwt
from passlib.context import CryptContext

from src.core.config import settings
from src.core.exceptions import UnauthorizedError

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(plain_password: str) -> str:
    """Genera el hash bcrypt de una password."""
    return pwd_context.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verifica una password contra su hash bcrypt."""
    try:
        return pwd_context.verify(plain_password, password_hash)
    except ValueError:
        # Hash malformado o algoritmo no soportado.
        return False


def create_access_token(
    subject: str,
    role: str,
    expires_delta: timedelta | None = None,
) -> str:
    """Crea un access token JWT firmado."""
    now = datetime.now(timezone.utc)
    expire = now + (
        expires_delta
        if expires_delta is not None
        else timedelta(minutes=settings.access_token_expire_minutes)
    )
    payload: dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": expire,
    }
    return jwt.encode(
        payload,
        settings.jwt_secret_key.get_secret_value(),
        algorithm=settings.jwt_algorithm,
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decodifica y valida un access token. Lanza UnauthorizedError si falla."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key.get_secret_value(),
            algorithms=[settings.jwt_algorithm],
        )
    except ExpiredSignatureError as exc:
        raise UnauthorizedError(
            "El token ha expirado",
            code="TOKEN_EXPIRED",
        ) from exc
    except JWTError as exc:
        raise UnauthorizedError(
            "Token invalido",
            code="INVALID_TOKEN",
        ) from exc

    if payload.get("type") != "access" or not payload.get("sub"):
        raise UnauthorizedError("Token invalido", code="INVALID_TOKEN")

    return payload
