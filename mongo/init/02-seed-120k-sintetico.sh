#!/bin/bash
set -eu

echo ">> Seed de 120k_sintetico en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const dbName = process.env.MONGO_APP_DB;
const targetDb = db.getSiblingDB(dbName);

const collectionName = "120k_sintetico";
const existingCollections = targetDb.getCollectionNames();

if (existingCollections.includes(collectionName)) {
  print(`La colección '${collectionName}' ya existe. Se omite el seed.`);
  quit(0);
} else {
  targetDb.createCollection(collectionName);
  print(`Colección creada: ${collectionName}`);
}
EOF

echo ">> Importando dataset JSONL en 120k_sintetico..."

mongoimport \
  --host 127.0.0.1 \
  --port 27017 \
  --username "${MONGO_INITDB_ROOT_USERNAME}" \
  --password "${MONGO_INITDB_ROOT_PASSWORD}" \
  --authenticationDatabase admin \
  --db "${MONGO_APP_DB}" \
  --collection "120k_sintetico" \
  --file /docker-entrypoint-initdb.d/delinea_pam_synthetic_auditlogs_120k.jsonl \
  --type json

echo ">> Importación completada en 120k_sintetico."