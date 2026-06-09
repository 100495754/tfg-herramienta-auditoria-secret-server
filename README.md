# TFG-Auditoria

Repositorio de la herramienta de auditoria externa desarrollada para entornos de PAM Secret Server. El proyecto combina servicios Python, Rust, MongoDB y una interfaz React para recolectar logs, analizarlos, enriquecerlos con contexto PAM y consultarlos desde una aplicacion web.

## Como navegar por el proyecto

La documentacion tecnica de cada modulo esta en la carpeta `docs`:

- [Analisis](docs/README_analisis.md): motor Python de analisis, reglas, preprocesado y modelo ML.
- [API Worker](docs/README_api_worker.md): servicio Rust que sincroniza datos de Delinea/Secret Server y expone endpoints RPC internos.
- [API Module](docs/README_api-module.md): API FastAPI consumida por el frontend.
- [Frontend](docs/README_frontend.md): aplicacion React/Vite.
- [Mongo](docs/README_mongo.md): base de datos, colecciones y scripts de inicializacion.
- [Recolector](docs/README_recolector.md): servicio Rust que escucha logs CEF por TCP y los envia a Mongo y al analizador.

## Carpetas principales
- `analisis`: worker Python encargado de calcular riesgo con reglas, ML y contexto PAM.
- `api-module`: backend HTTP principal en FastAPI.
- `api_worker`: worker Rust para comunicarse con Delinea/Secret Server, cachear metadatos y atender consultas internas.
- `datasets`: datasets sinteticos y exportaciones auxiliares usadas para pruebas, inicializacion y entrenamiento.
- `docs`: documentacion navegable por modulo.
- `frontend`: interfaz web React/Vite.
- `mongo`: configuracion de MongoDB y scripts de seed.
- `recolector`: servicio Rust de ingesta de logs.
- `simulador`: scripts para simular logs y probar deteccion con datos generados.

## Ejecucion general

La forma mas directa de levantar el sistema completo es desde la raiz:

```bash
docker compose up --build
```

Para incluir el frontend de desarrollo con Vite:

```bash
docker compose --profile dev up --build
```

El `docker-compose.yml` raiz define MongoDB, `api-worker`, `audit-api`, `analysis-worker`, `collector` y perfiles opcionales de frontend. Cada modulo tambien tiene instrucciones concretas en su README dentro de `docs`.

## Pruebas

Los comandos de pruebas estan documentados por modulo en `docs`. Como resumen:

- Python/analisis: `python -m unittest discover -s tests` desde `analisis`.
- Rust/api_worker: `cargo test` desde `api_worker`.
- Rust/recolector: `cargo test` desde `recolector`.
- Frontend: `npm run lint` y `npm run build` desde `frontend`.

Algunos modulos, como `api-module` y `mongo`, no incluyen una suite automatizada propia en el repositorio; sus README explican como validarlos mediante arranque, health checks o scripts de inicializacion.
