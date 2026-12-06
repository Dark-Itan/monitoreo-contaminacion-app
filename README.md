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

## Produccion (Railway + Supabase)

- **API:** <https://api-aeris-production.up.railway.app>
- **Healthcheck:** <https://api-aeris-production.up.railway.app/health>
- **Documentacion:** <https://api-aeris-production.up.railway.app/docs>
- **Railway:** proyecto `api-aeris`, servicio `api-aeris`, builder Railpack.
- **Arranque:** `uvicorn src.main:app --host 0.0.0.0 --port $PORT`.
- **Pre-deploy:** `alembic upgrade head` (idempotente).
- **Migraciones:** `0005_create_meteorology` (head).
- **Base de datos:** PostgreSQL 15 en Supabase (pooler de sesion, puerto 5432).
- **CORS:** `https://monitoreo-web-aeris.vercel.app,http://localhost:5173`.
- **Admin:** `admin@monitoreo.com`, rol `admin`. La contrasena no se versiona.

Verificacion:

```powershell
Invoke-RestMethod https://api-aeris-production.up.railway.app/health
# {"status":"ok","db":"ok","version":"1.0.0"}
```

Despliegue (desde la raiz del monorepo):

```powershell
railway up ./api-monitoreo --path-as-root --service api-aeris --ci
```

La guia operativa completa (variables, CORS, migraciones, troubleshooting y
detalles de la cuenta de Vercel) esta en `../infra/README.md`.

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
