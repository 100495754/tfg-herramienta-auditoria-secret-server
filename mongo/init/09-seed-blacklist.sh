#!/bin/bash
set -eu

echo ">> Seed de blacklist en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const targetDb = db.getSiblingDB(process.env.MONGO_APP_DB);
const col = targetDb.getCollection("blacklist");

const defaults = [
  {
    entity_type: "USER",
    entity_value: "hacker.demo",
    reason: "Cuenta de demostración usada en simulaciones de ataque — alerta siempre",
    is_active: true,
    created_by: "system",
    created_at: new Date(),
    expires_at: null
  },
  {
    entity_type: "IP",
    entity_value: "192.168.99.99",
    reason: "IP detectada en intentos de fuerza bruta repetidos",
    is_active: true,
    created_by: "system",
    created_at: new Date(),
    expires_at: null
  },
  {
    entity_type: "SECRET_NAME",
    entity_value: "prod-db-root",
    reason: "Secreto de root de producción — cualquier acceso debe generar alerta inmediata",
    is_active: true,
    created_by: "system",
    created_at: new Date(),
    expires_at: null
  }
];

let inserted = 0;
for (const doc of defaults) {
  const exists = col.findOne({ entity_type: doc.entity_type, entity_value: doc.entity_value, is_active: true });
  if (!exists) {
    col.insertOne(doc);
    print(`[seed-blacklist] Insertado: ${doc.entity_type} — ${doc.entity_value}`);
    inserted++;
  } else {
    print(`[seed-blacklist] Ya existe, se omite: ${doc.entity_type} — ${doc.entity_value}`);
  }
}

print(`[seed-blacklist] Completado. ${inserted} entradas insertadas.`);
EOF