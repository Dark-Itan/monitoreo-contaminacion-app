# Aeris ? API de Monitoreo de Contaminaci?n Atmosf?rica

API RESTful para la gesti?n y an?lisis de calidad del aire: estaciones, mediciones de contaminantes, meteorolog?a, interpolaci?n espacial (IDW/Kriging), zonas cr?ticas y generaci?n de reportes PDF.

**Producci?n:** https://api-aeris-production.up.railway.app  
> En producci?n, la documentaci?n interactiva (`/docs`, `/redoc`, `/openapi.json`) est? deshabilitada por seguridad.

---

## Stack tecnol?gico

| Capa | Tecnolog?a |
|---|---|
| Framework | FastAPI (Python 3.11) |
| ORM / Migraciones | SQLAlchemy 2 + Alembic |
| Validaci?n | Pydantic v2 |
| Autenticaci?n | JWT (Bearer) + bcrypt |
| Interpolaci?n | NumPy + PyKrige (Kriging ordinario) / IDW |
| Reportes PDF | WeasyPrint (HTML ? PDF) |
| Importaci?n de datos | pandas + openpyxl (CSV/XLSX) |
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
  main.py               # composici?n de la app FastAPI
alembic/                # migraciones
```

Cada feature separa:
- `domain`: entidades y reglas de negocio.
- `application`: casos de uso/servicios y esquemas.
- `infrastructure`: repositorios/adaptadores (SQLAlchemy).
- `routes.py`: capa HTTP (transporte).

## M?dulos / endpoints principales

| M?dulo | Prefijo | Descripci?n |
|---|---|---|
| Auth | `/api/v1/auth` | Login JWT, registro y gesti?n de usuarios (roles) |
| Estaciones | `/api/v1/stations` | CRUD de estaciones + reporte PDF por estaci?n |
| Mediciones | `/api/v1/measurements` | CRUD, consulta por filtros e importaci?n CSV/XLSX |
| Meteorolog?a | `/api/v1/meteorology` | Variables meteorol?gicas por estaci?n/fecha |
| Mapas | `/api/v1/maps` | Heatmap (IDW/Kriging), zonas cr?ticas, exportaci?n de mapa a PDF |
| Geograf?a | `/api/v1/geo` | Puntos, pol?gonos de zona, elevaci?n (SRTM) e importaci?n |
| Anal?tica | `/api/v1/analytics` | Agregaciones/series para gr?ficas |
| Reportes | `/api/v1/reports` | Reportes/exportaciones |
| Health | `/health` | Estado del servicio y de la base de datos |

## Seguridad

- **JWT Bearer** con control de acceso por rol (RBAC: `admin`, `tecnico`, etc.).
- **Rate limiting**: 5 intentos/min por IP en `POST /auth/login` y 100 req/min global por IP.
- **CORS** restringido por or?genes configurados.
- **Cabeceras de seguridad**: `X-Content-Type-Options`, `X-Frame-Options`, `Strict-Transport-Security`, `Content-Security-Policy`.
- **Validaci?n de uploads**: extensi?n/MIME y parseo real (pandas) para importaciones CSV/XLSX.
- **Swagger deshabilitado** en producci?n.

## Instalaci?n y ejecuci?n local

### Requisitos
- Python 3.11+
- PostgreSQL (o cadena de conexi?n compatible)

### 1) Crear entorno e instalar dependencias
```bash
python -m venv .venv
# Windows (PowerShell)
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

### 2) Configurar variables de entorno
Crea un archivo `.env` en la ra?z de `api-monitoreo/` (ejemplo):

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

> La configuraci?n se carga con Pydantic Settings (`src/core/config.py`). Ajusta los nombres seg?n tu entorno.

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

- El heatmap soporta m?todo `IDW` y `KRIGING` (PyKrige, kriging ordinario) con grilla configurable y filtro por contaminante/fecha/hora.
- La exportaci?n de mapa a PDF recibe la captura real del mapa (canvas) desde el frontend y la incrusta en el reporte.
