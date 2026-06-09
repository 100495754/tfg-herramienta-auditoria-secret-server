# Modulo `api_worker`

Servicio Rust que se comunica con Delinea/Secret Server, sincroniza metadatos en MongoDB y ofrece un pequeno servidor HTTP interno para health, sincronizacion forzada y deep-dive de secretos.

## Papel dentro del sistema

El `api_worker` mantiene una cache en MongoDB (`api_cache`) con carpetas, permisos, usuarios, grupos, roles, templates y metadatos de secretos. El modulo `analisis` lo consulta cuando necesita enriquecer un evento de riesgo con contexto PAM.

## Archivos y carpetas

- `Cargo.toml` y `Cargo.lock`: definicion del crate Rust y versiones bloqueadas.
- `Dockerfile`: build multi-stage y runtime con healthcheck HTTP en `/health`.
- `src/main.rs`: carga `.env`, inicializa logging/tracing y arranca el orquestador.
- `src/config.rs`: construye `WorkerConfig` desde variables como URLs de Delinea, credenciales, Mongo y puerto RPC.
- `src/orchestrator.rs`: coordina autenticacion, sincronizacion periodica, sincronizacion forzada y servidor RPC.
- `src/errors.rs`: tipos de error propios del worker.
- `src/lib.rs`: expone modulos para el binario y tests.
- `src/delinea/client.rs`: cliente HTTP autenticado, renovacion de token y reintentos ante errores transitorios.
- `src/delinea/api_calls.rs`: llamadas de alto nivel a Delinea/Secret Server: carpetas, permisos, usuarios, grupos, roles, templates y secretos.
- `src/delinea/models.rs`: DTOs y transformaciones de respuestas de Delinea.
- `src/cache/manager.rs`: upserts en MongoDB y registro de eventos del sistema.
- `src/rpc/server.rs`: servidor Axum y rutas internas.
- `src/rpc/handlers.rs`: handlers de `/health`, `/sync/force`, `/sync/status` y `/deep-dive/:secret_id`.
- `tests/`: tests unitarios e integracion con `wiremock`; algunos tests apuntan a Secret Server real si se configuran variables.
- `.env`: configuracion local con credenciales y endpoints.

## Endpoints internos

- `GET /health`: estado del worker, Delinea y MongoDB.
- `POST /sync/force`: lanza una sincronizacion bajo demanda.
- `GET /sync/status`: devuelve el ultimo reporte de sincronizacion.
- `GET /deep-dive/:secret_id`: pide metadatos de un secreto concreto, cachea el resultado y devuelve contexto resumido.

## Configuracion relevante

Variables principales:

- `DELINEA_BASE_URL`, `DELINEA_SITE_URL`, `DELINEA_API_BASE_URL`.
- `DELINEA_USERNAME`, `DELINEA_PASSWORD`, `DELINEA_DOMAIN`.
- `DELINEA_DISABLE_PROXY`, `DELINEA_ACCEPT_INVALID_CERTS`.
- `MONGO_URI`, `MONGO_DB_NAME`.
- `WORKER_RPC_PORT`, por defecto `9200`.
- `SYNC_INTERVAL_HOURS` o `SYNC_INTERVAL_SECONDS`.
- `RUST_LOG` y `LOG_FORMAT` para logging.

## Ejecucion

Desde `api_worker`:

```bash
cargo run
```

Con Docker desde la raiz del proyecto:

```bash
docker compose up --build api-worker
```

El servicio necesita MongoDB disponible y credenciales validas de Delinea para completar la autenticacion inicial.

## Pruebas

Desde `api_worker`:

```bash
cargo test
```

Para ver logs durante los tests:

```bash
RUST_LOG=debug cargo test -- --nocapture
```

La suite incluye tests con `wiremock` para llamadas HTTP y tests de modelos/cache. Los tests que dependan de una instancia real de Secret Server requieren variables de entorno validas y conectividad.
