"""Punto de entrada de la API de monitoreo de contaminacion atmosferica."""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from src.core.config import settings
from src.core.database import check_database
from src.core.exceptions import register_exception_handlers
from src.core.rate_limit import limiter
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
    is_dev = settings.environment == "development"
    app = FastAPI(
        title=settings.app_name,
        version=settings.app_version,
        description=(
            "API del Sistema de Monitoreo de Contaminacion Atmosferica. "
            "Autenticacion JWT, CRUDs por estacion, interpolacion IDW y reportes."
        ),
        openapi_tags=OPENAPI_TAGS,
        docs_url="/docs" if is_dev else None,
        redoc_url="/redoc" if is_dev else None,
        openapi_url="/openapi.json" if is_dev else None,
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

    # Rate limiting (global 100/min por IP; login tiene l?mite m?s estricto).
    app.state.limiter = limiter
    app.add_middleware(SlowAPIMiddleware)

    @app.exception_handler(RateLimitExceeded)
    async def _rate_limit_handler(request: Request, exc: RateLimitExceeded) -> JSONResponse:
        return JSONResponse(
            status_code=429,
            content={"detail": "Demasiadas peticiones. Intenta de nuevo m?s tarde."},
        )

    @app.middleware("http")
    async def security_headers_middleware(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
        response.headers["Content-Security-Policy"] = "default-src 'self'"
        return response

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
    from src.features.stations.routes import router as stations_router
    from src.features.measurements.routes import router as measurements_router
    from src.features.meteorology.routes import router as meteorology_router
    from src.features.maps.routes import router as maps_router
    from src.features.analytics.routes import router as analytics_router

    app.include_router(auth_router, prefix=settings.api_v1_prefix)
    app.include_router(geography_router, prefix=settings.api_v1_prefix)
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
