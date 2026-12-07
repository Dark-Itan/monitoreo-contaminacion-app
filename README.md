# Aeris — API de Monitoreo de Contaminación Atmosférica

API RESTful para la gestión y análisis de calidad del aire: estaciones, mediciones de contaminantes, meteorología, interpolación espacial (IDW/Kriging), zonas críticas y generación de reportes PDF.

**Producción:** https://api-aeris-production.up.railway.app  
> En producción, la documentación interactiva (`/docs`, `/redoc`, `/openapi.json`) está deshabilitada por seguridad.

---

## Stack tecnológico

| Capa | Tecnología |
|---|---|
| Framework | FastAPI (Python 3.11) |
| ORM / Migraciones | SQLAlchemy 2 + Alembic |
| Validación | Pydantic v2 |
| Autenticación | JWT (Bearer) + bcrypt |
| Interpolación | NumPy + PyKrige (Kriging ordinario) / IDW |
| Reportes PDF | WeasyPrint (HTML → PDF) |
| Importación de datos | pandas + openpyxl (CSV/XLSX) |
| Base de datos | PostgreSQL (Supabase) |
| Rate limiting | SlowAPI |
| Contenedor | Docker (`python:3.11-slim-bookworm`) |

## Arquitectura

El proyecto sigue **arquitectura hexagonal (ports & adapters)** organizada por *features*:

```text
src/
  core/                 # config, db, seguridad, errores, rate limit, utilidades
  features/
    auth/               # domain / application / infrastructure / routes
    stations/
    measurements/
    meteorology/
    maps/
    geography/
    reports/
    analytics/
  main.py               # composición de la app FastAPI
alembic/                # migraciones
```

Cada feature separa:
- `domain`: entidades y reglas de negocio.
- `application`: casos de uso/servicios y esquemas.
- `infrastructure`: repositorios/adaptadores (SQLAlchemy).
- `routes.py`: capa HTTP (transporte).

## Módulos / endpoints principales

| Módulo | Prefijo | Descripción |
|---|---|---|
| Auth | `/api/v1/auth` | Login JWT, registro y gestión de usuarios (roles) |
| Estaciones | `/api/v1/stations` | CRUD de estaciones + reporte PDF por estación |
| Mediciones | `/api/v1/measurements` | CRUD, consulta por filtros e importación CSV/XLSX |
| Meteorología | `/api/v1/meteorology` | Variables meteorológicas por estación/fecha |
| Mapas | `/api/v1/maps` | Heatmap (IDW/Kriging), zonas críticas, exportación de mapa a PDF |
| Geografía | `/api/v1/geo` | Puntos, polígonos de zona, elevación (SRTM) e importación |
| Analítica | `/api/v1/analytics` | Agregaciones/series para gráficas |
| Reportes | `/api/v1/reports` | Reportes/exportaciones |
| Health | `/health` | Estado del servicio y de la base de datos |

## Seguridad

- **JWT Bearer** con control de acceso por rol (RBAC: `admin`, `tecnico`, etc.).
- **Rate limiting**: 5 intentos/min por IP en `POST /auth/login` y 100 req/min global por IP.
- **CORS** restringido por orígenes configurados.
- **Cabeceras de seguridad**: `X-Content-Type-Options`, `X-Frame-Options`, `Strict-Transport-Security`, `Content-Security-Policy`.
- **Validación de uploads**: extensión/MIME y parseo real (pandas) para importaciones CSV/XLSX.
- **Swagger deshabilitado** en producción.

## Instalación y ejecución local

### Requisitos
- Python 3.11+
- PostgreSQL (o cadena de conexión compatible)

### 1) Crear entorno e instalar dependencias
```bash
python -m venv .venv
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2) Configurar variables de entorno
Crea un archivo `.env` en la raíz de `api-monitoreo/` (ejemplo):

```env
ENVIRONMENT=development
DB_HOST=localhost
DB_PORT=5432
DB_USER=postgres
DB_PASSWORD=postgres
DB_NAME=monitoreo

JWT_SECRET=change-me
JWT_ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=60

CORS_ORIGINS=["http://localhost:5173"]
```

> La configuración se carga con Pydantic Settings (`src/core/config.py`). Ajusta los nombres según tu entorno.

### 3) Migraciones
```bash
alembic upgrade head
```

### 4) Levantar el servidor
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

- API: `http://localhost:8000`
- Health: `http://localhost:8000/health`
- Docs (solo desarrollo): `http://localhost:8000/docs`

## Docker

```bash
docker build -t aeris-api .
docker run --env-file .env -p 8000:8000 aeris-api
```

## Notas

- El heatmap soporta método `IDW` y `KRIGING` (PyKrige, kriging ordinario) con grilla configurable y filtro por contaminante/fecha/hora.
- La exportación de mapa a PDF recibe la captura real del mapa (canvas) desde el frontend y la incrusta en el reporte.
