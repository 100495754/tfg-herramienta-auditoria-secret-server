# Modulo `api-module`

API principal del sistema, implementada con FastAPI. Expone los endpoints consumidos por el frontend para autenticacion, dashboard, logs, alertas, reglas, listas blancas/negras, usuarios, health, modelos y deep-dive.

## Papel dentro del sistema

`api-module` consulta MongoDB, aplica autenticacion JWT y actua como frontera HTTP para la interfaz web. Tambien delega algunas consultas internas al `api_worker`, por ejemplo para obtener contexto de secretos.

## Archivos y carpetas

- `main.py`: crea la aplicacion FastAPI, configura CORS e incluye todos los routers.
- `config.py`: carga `.env` y centraliza variables de app, MongoDB, JWT, health checks y `WORKER_RPC_URL`.
- `requirements.txt`: dependencias Python.
- `Dockerfile`: imagen Python 3.11 con `uvicorn main:app`.
- `compose.yml`: compose especifico del modulo conectado a la red externa `tfg-net`.
- `api/routers/`: definicion de endpoints HTTP.
- `api/services/`: logica de negocio y acceso a MongoDB.
- `api/schemas/`: modelos Pydantic de request/response.
- `api/utils/`: helpers compartidos de autenticacion, fechas, filtros y serializacion.
- `.env`: configuracion local del modulo.

## Routers principales

- `auth_endpoints.py`: login, logout, refresh token, perfil y 2FA.
- `dashboard.py`: metricas, graficas y actividad reciente.
- `logs.py`: busqueda, detalle y exportacion de logs.
- `alerts.py`: listado, actualizacion e historico de alertas.
- `rules.py`: resumen y CRUD de reglas dinamicas.
- `whitelist.py` y `blacklist.py`: gestion de listas de exclusion o bloqueo.
- `policies.py`: politicas de horario u otras reglas globales.
- `retention.py`: configuracion de retencion y purga de logs.
- `users.py`: alta y listado de usuarios administrativos.
- `health.py`: estado de servicios internos.
- `models.py`: estado y reentrenamiento del modelo.
- `system_events.py`: eventos operativos registrados por servicios.

## Configuracion relevante

Variables principales:

- `APP_HOST`, `APP_PORT`, `API_PREFIX`, `CORS_ORIGINS`.
- `MONGO_URI`, `MONGO_DB_NAME` y colecciones.
- `JWT_SECRET_KEY`, `JWT_ALGORITHM`, expiracion de access y refresh tokens.
- `ADMIN_EMAIL`, `ADMIN_PASSWORD`.
- `WORKER_RPC_URL` para comunicarse con `api_worker`.

## Ejecucion

Desde `api-module`:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

Con Docker desde la raiz:

```bash
docker compose up --build audit-api
```

La API necesita MongoDB y, para ciertas rutas, `api_worker`.

## Pruebas

Este modulo no contiene una suite automatizada propia en el repositorio. Para una validacion rapida:

```bash
python -m compileall .
uvicorn main:app --host 127.0.0.1 --port 8000
```

Con el servicio arrancado y variables correctas, comprobar:

```bash
curl http://127.0.0.1:8000/
curl http://127.0.0.1:8000/api/v1/health
```

La ruta `/api/v1/health` esta protegida por autenticacion, por lo que puede requerir token JWT.
