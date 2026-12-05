"""Configuracion central de la aplicacion.

Toda la conexion a base de datos se construye dinamicamente a partir de
variables de entorno (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME).
No se hardcodea localhost: el valor por defecto del .env de desarrollo es
solo eso, un valor de desarrollo, y en AWS se inyecta la IP privada de la
instancia PostgreSQL.
"""
from __future__ import annotations

from functools import lru_cache
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    # --- Aplicacion ---
    app_name: str = "API Monitoreo de Contaminacion Atmosferica"
    app_version: str = "1.0.0"
    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = False
    api_v1_prefix: str = "/api/v1"

    # --- Base de datos (obligatorias: sin defaults para no hardcodear) ---
    db_host: str
    db_port: int = 5432
    db_user: str
    db_password: SecretStr
    db_name: str
    db_echo: bool = False

    # --- Seguridad / JWT ---
    jwt_secret_key: SecretStr
    jwt_algorithm: str = "HS256"
    access_token_expire_minutes: int = 60

    # --- CORS: lista separada por comas ---
    cors_origins: str = "http://localhost:5173"

    @property
    def database_url(self) -> str:
        """Construye la URL de SQLAlchemy a partir de las variables DB_*."""
        return URL.create(
            drivername="postgresql+psycopg2",
            username=self.db_user,
            password=self.db_password.get_secret_value(),
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        ).render_as_string(hide_password=False)

    @property
    def cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    @property
    def is_production(self) -> bool:
        return self.environment == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
