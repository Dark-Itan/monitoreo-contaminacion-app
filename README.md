# API Monitoreo de Contaminacion Atmosferica

Backend FastAPI con arquitectura hexagonal por features. La fuente de verdad
de endpoints es `../CONTRATO.md`; el `openapi.json` se exporta a la raiz del
workspace al finalizar la implementacion.

## Stack

FastAPI · SQLAlchemy 2 · Alembic · Pydantic V2 · PostgreSQL 15 ·
passlib[bcrypt] · python-jose · numpy · scipy · pandas · WeasyPrint · uvicorn

## Setup local (Windows)

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt

# 1. Configuracion: copiar y ajustar (JWT_SECRET_KEY obligatorio)
Copy-Item .env.example .env
py -c "import secrets; print(secrets.token_urlsafe(64))"   # pegar en JWT_SECRET_KEY

# 2. Base de datos de desarrollo (SOLO local)
docker compose up -d

# 3. Migraciones
alembic upgrade head

# 4. Servidor
uvicorn src.main:app --reload
```

- Documentacion: http://localhost:8000/docs
- Healthcheck: http://localhost:8000/health
- Si el puerto 5432 ya esta ocupado, usar `DB_PORT=5433` en `.env`.
  `docker-compose.yml` publica el puerto indicado en `DB_PORT`.

## Configuracion para AWS

La aplicacion se despliega en tres instancias separadas:

1. **PostgreSQL**: instancia dedicada (RDS/EC2). No expone su puerto a internet.
2. **Backend (esta app)**: `.env` con `DB_HOST=<IP privada de la BD>`,
   `DB_PORT=5432`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`, `JWT_SECRET_KEY` y
   `CORS_ORIGINS=http://<IP_FRONT>`.
3. **Frontend**: React; consume `http://<IP_BACK>/api/v1`.

`core/config.py` construye `DATABASE_URL` exclusivamente desde variables de
entorno. No hay `localhost` hardcodeado en el codigo. `docker-compose.yml` es
solo para desarrollo local.

## Estructura

```
src/
├─ main.py                 # app, CORS, routers, exception handlers, /health
├─ core/                   # config, database (UoW), security (JWT+bcrypt),
│                          # exceptions, deps, schemas, pdf
└─ features/<feature>/
   ├─ domain/              # entidades, Protocolos de repositorio, reglas puras
   ├─ application/         # schemas Pydantic V2 + casos de uso
   ├─ infrastructure/      # modelos SQLAlchemy, repositorios, adaptadores
   ├─ dependencies.py      # providers
   └─ routes.py            # solo HTTP, sin logica de negocio
```

## Estado

- [x] Paso 1: bootstrap, dependencias, PostgreSQL dev, esqueleto hexagonal
- [x] Paso 2: core (config, database, security, exceptions, healthcheck)
- [x] Paso 3: auth completo + migracion `0001` + bootstrap de admin
- [x] Paso 4: geography (points, polygons, CSV parcial, elevation grid deterministico)
- [x] Paso 5: stations (CRUD, filtros, toggle, code unico, FK zone_id)
- [x] Paso 6: measurements (paginacion, rangos, unidad, estacion activa, CSV parcial)
- [x] Paso 7: meteorology (POST/GET, rangos meteorologicos, estacion activa)
- [x] Paso 8: maps (IDW numpy, heatmap, zonas criticas con scipy.ndimage.label)
- [x] Paso 9: analytics (series/compare/report) + maps export PDF (fallback 503 sin GTK)
- [ ] Paso 10-11: integracion, verificacion y export de `openapi.json`
