#!/bin/bash
set -eu

echo ">> Seed de whitelist en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const targetDb = db.getSiblingDB(process.env.MONGO_APP_DB);
const col = targetDb.getCollection("whitelist");

const defaults = [
  {
    entity_type: "USER",
    entity_value: "svc_backup",
    reason: "Cuenta de servicio de backup — accesos nocturnos esperados",
    is_active: true,
    created_by: "system",
    created_at: new Date(),
    expires_at: null
  },
  {
    entity_type: "IP",
    entity_value: "10.0.0.1",
    reason: "Gateway interno de monitorización — tráfico frecuente normal",
    is_active: true,
    created_by: "system",
    created_at: new Date(),
    expires_at: null
  },
  {
    entity_type: "SECRET_NAME",
    entity_value: "healthcheck-readonly-token",
    reason: "Token de solo lectura usado por los healthchecks automatizados",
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
    print(`[seed-whitelist] Insertado: ${doc.entity_type} — ${doc.entity_value}`);
    inserted++;
  } else {
    print(`[seed-whitelist] Ya existe, se omite: ${doc.entity_type} — ${doc.entity_value}`);
  }
}

print(`[seed-whitelist] Completado. ${inserted} entradas insertadas.`);
EOF