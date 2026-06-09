#!/usr/bin/env bash
set -eu

echo ">> Inicializando Mongo para la base de datos: ${MONGO_APP_DB}"

mongosh --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<EOF
const dbName = "${MONGO_APP_DB}";
const targetDb = db.getSiblingDB(dbName);

const collections = cat("/docker-entrypoint-initdb.d/collections.json");
const collectionNames = JSON.parse(collections);

const existing = targetDb.getCollectionNames();

for (const name of collectionNames) {
  if (!existing.includes(name)) {
    targetDb.createCollection(name);
    print("Colección creada: " + name);
  } else {
    print("Colección ya existente, se omite: " + name);
  }
}

print("Inicialización completada para DB: " + dbName);
EOF