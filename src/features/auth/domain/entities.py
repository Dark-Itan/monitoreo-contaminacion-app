"""Entidades y enums del dominio de autenticacion (sin frameworks)."""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from uuid import UUID


class Role(str, Enum):
    ADMIN = "admin"
    TECNICO = "tecnico"
    ANALISTA = "analista"
    CONSULTA = "consulta"


@dataclass(frozen=True, slots=True)
class User:
    id: UUID
    email: str
    password_hash: str
    full_name: str
    role: Role
    is_active: bool
    created_at: datetime
