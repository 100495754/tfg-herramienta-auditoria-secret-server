# Modulo `mongo`

Configuracion de MongoDB para el sistema. Incluye `compose.yml` y scripts de inicializacion que crean colecciones y cargan datos base/sinteticos.

## Papel dentro del sistema

MongoDB almacena logs, analisis, alertas, usuarios, reglas, listas blancas/negras, estadisticas de dashboard, cache de Delinea y eventos del sistema. Es la dependencia comun de `api-module`, `analisis`, `api_worker` y `recolector`.

## Archivos y carpetas

- `compose.yml`: levanta `mongo:7`, monta `init/` en `/docker-entrypoint-initdb.d` y expone el puerto configurado por `MONGO_HOST_PORT`.
- `.env`: credenciales y variables usadas por el contenedor. No exponer secretos reales.
- `init/`: scripts ejecutados automaticamente por la imagen oficial de MongoDB al crear una base nueva.
- `init/collections.json`: lista de colecciones base.
- `init/delinea_pam_synthetic_auditlogs_120k.jsonl`: dataset sintetico usado para seed.

## Scripts de inicializacion
Estos scripts permiten inicializar las colecciones con datos genéricos. Están hechos con fines de desarrollo, se pueden omitir excepto `00-init-db.sh` y `05-seed-admin-user.sh`.

- `00-init-db.sh`: inicializacion general de base de datos y colecciones.
- `01-seed-dashboard-stats.sh`: datos iniciales para estadisticas de dashboard.
- `02-seed-120k-sintetico.sh`: carga del dataset sintetico de eventos.
- `03-seed-settings.sh`: configuracion inicial.
- `04-seed-dynamic-rules.sh`: reglas dinamicas iniciales.
- `05-seed-admin-user.sh`: usuario administrador inicial. (Importante)
- `06-seed-rules-stats.sh`: estadisticas para reglas.
- `07-seed-frequency-access.sh`: datos agregados de frecuencia de acceso.
- `08-seed-whitelist.sh`: entradas iniciales de whitelist.
- `09-seed-blacklist.sh`: entradas iniciales de blacklist.

## Ejecucion

Desde `mongo`:

```bash
docker compose up -d
```

Desde la raiz, como parte del sistema completo:

```bash
docker compose up --build mongo
```

Los scripts de `init/` solo se ejecutan automaticamente cuando Mongo crea el volumen por primera vez. Si el volumen `mongo_data` ya existe, no se vuelven a aplicar salvo que se recree el volumen de forma deliberada.

## Pruebas

No hay tests automatizados propios para este modulo. Para validar que Mongo arranca:

```bash
docker compose ps
docker exec -it tfg-mongo mongosh --eval "db.adminCommand('ping')"
```

Tambien se puede revisar que existen colecciones esperadas:

```bash
docker exec -it tfg-mongo mongosh tfg_auditoria --eval "db.getCollectionNames()"
```

Si el contenedor usa autenticacion, anadir usuario, password y `--authenticationDatabase admin` segun el `.env` local.
