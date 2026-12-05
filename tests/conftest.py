"""Fixtures y configuracion base de pytest.

Define variables de entorno minimas antes de importar src.core.config, para
que los tests unitarios no dependan del .env local ni de una base de datos.
"""
from __future__ import annotations

import os

os.environ.setdefault("DB_HOST", "localhost")
os.environ.setdefault("DB_PORT", "5432")
os.environ.setdefault("DB_USER", "test")
os.environ.setdefault("DB_PASSWORD", "test")
os.environ.setdefault("DB_NAME", "test")
os.environ.setdefault("JWT_SECRET_KEY", "test-secret-key-only-for-unit-tests")
