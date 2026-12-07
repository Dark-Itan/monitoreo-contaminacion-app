"""Punto de entrada de la API de monitoreo de contaminacion atmosferica."""
from __future__ import annotations

import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.core.config import settings
from src.core.database import check_database
from src.core.exceptions import register_exception_handlers
from src.core.schemas import HealthResponse

logging.basicConfig(
    level=logging.DEBUG if settings.debug else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)

logger = logging.getLogger(__name__)

OPENAPI_TAGS = [
    {"name": "Health", "description": "Estado del servicio y de la base de datos"},
    {"name": "Auth", "description": "Autenticacion y gestion de usuarios"},
    {"name": "Geografia", "description": "Puntos, poligonos e importacion geografica"},
    {"name": "Estaciones", "description": "CRUD de estaciones de monitoreo"},
    {"name": "Mediciones", "description": "Mediciones de contaminantes e importacion CSV"},
    {"name": "Meteorologia", "description": "Variables meteorologicas por estacion"},
    {"name": "Mapas", "description": "Interpolacion IDW, zonas criticas y exportacion"},
    {"name": "Analitica", "description": "Series temporales, comparativas y reportes"},
]


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "API del Sistema de Monitoreo de Contaminacion Atmosferica. "
            "Autenticacion JWT, CRUDs por estacion, interpolacion IDW y reportes."
        ),
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
    )

    if settings.cors_origin_list:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origin_list,
            allow_credentials=True,
            allow_methods=["*"],
            allow_headers=["*"],
        )

    register_exception_handlers(app)

    @app.get(
        "/health",
        response_model=HealthResponse,
        tags=["Health"],
        summary="Healthcheck",
    )
    def health() -> HealthResponse | JSONResponse:
        db_ok = check_database()
        if not db_ok:
            logger.error("Healthcheck: la base de datos no responde")
            return JSONResponse(
                status_code=503,
                content={
                    "status": "degraded",
                    "db": "error",
                    "version": settings.app_version,
                },
            )
        return HealthResponse(
            status="ok",
            db="ok",
            version=settings.app_version,
        )

    # Los routers de features se incorporan aqui a medida que se implementan.
    from src.features.auth.routes import router as auth_router
    from src.features.geography.routes import router as geography_router
    from src.features.geo.routes import router as geo_router
    from src.features.stations.routes import router as stations_router
    from src.features.measurements.routes import router as measurements_router
    from src.features.meteorology.routes import router as meteorology_router
    from src.features.maps.routes import router as maps_router
    from src.features.analytics.routes import router as analytics_router

    app.include_router(auth_router, prefix=settings.api_v1_prefix)
    app.include_router(geography_router, prefix=settings.api_v1_prefix)
    app.include_router(geo_router, prefix=settings.api_v1_prefix)
    app.include_router(stations_router, prefix=settings.api_v1_prefix)
    app.include_router(measurements_router, prefix=settings.api_v1_prefix)
    app.include_router(meteorology_router, prefix=settings.api_v1_prefix)
    app.include_router(maps_router, prefix=settings.api_v1_prefix)
    app.include_router(analytics_router, prefix=settings.api_v1_prefix)

    logger.info(
        "Aplicacion iniciada (env=%s, api=%s)",
        settings.environment,
        settings.api_v1_prefix,
    )
    return app


app = create_app()
