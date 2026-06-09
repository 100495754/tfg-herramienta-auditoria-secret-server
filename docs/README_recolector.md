# Modulo `recolector`

Servicio Rust de ingesta de logs. Escucha eventos CEF por TCP, los transforma a la estructura interna `AuditLog`, los guarda en MongoDB por lotes y los envia al worker Python de `analisis`.

## Papel dentro del sistema

Es la puerta de entrada de logs. Un servidor Secret Server, o un simulador, manda logs CEF al puerto del recolector. El recolector parsea cada linea, persiste el evento bruto en MongoDB y lo remite al analizador para que se calcule riesgo.

## Archivos y carpetas

- `Cargo.toml` y `Cargo.lock`: crate Rust y dependencias.
- `Dockerfile`: build release y runtime Debian.
- `compose.yml`: compose especifico del recolector, expone `5141`.
- `src/main.rs`: configura MongoDB, canales internos, writer a Python, listener TCP y servidor de estado.
- `src/listener.rs`: servidor TCP que acepta conexiones y envia lineas no vacias a un canal.
- `src/cefParser.rs`: parser CEF y mapeo a campos canonicos de auditoria.
- `src/auditLog.rs`: estructuras `Actor`, `Event`, `Resource`, `AnalysisMetadata` y `AuditLog`.
- `src/mongoWriter.rs`: escritura asincrona y por lotes en MongoDB.
- `src/pythonWriter.rs`: cliente TCP que reenvia logs al modulo `analisis`.
- `src/systemStatus.rs`: metricas de sistema, log periodico y servidor de estado.
- `.env`: configuracion local de puertos, Mongo y destino Python.

## Configuracion relevante

Variables principales:

- `MONGO_URI`, `MONGO_DB_NAME`, `MONGO_COLLECTION_EVENTS`.
- `MONGO_BATCH_SIZE` para escritura por lotes.
- `COLLECTOR_LISTEN_PORT`, por defecto `5141`.
- `PYTHON_TCP_HOST` y `PYTHON_TCP_PORT` para conectar con `analisis`.
- `RUST_LOG` para nivel de logs.

## Ejecucion

Desde `recolector`:

```bash
cargo run
```

Con Docker desde la raiz:

```bash
docker compose up --build collector
```

Para probar manualmente el listener con una linea CEF:

```bash
printf "CEF:0|Delinea|Secret Server|11.7|1001|Secret View|5|src=127.0.0.1 suser=test fileId=1 fname=demo\n" | nc localhost 5141
```

En Windows, si no esta disponible `nc`, usar `ncat` o cualquier cliente TCP equivalente.

## Pruebas

Desde `recolector`:

```bash
cargo test
```

La suite cubre parsing CEF, estructuras de auditoria, lectura de variables de entorno y comportamiento del listener TCP.
