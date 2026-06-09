#!/bin/bash
set -eu

echo ">> Seed de settings en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const targetDb = db.getSiblingDB(process.env.MONGO_APP_DB);
const col = targetDb.getCollection("settings");

const defaults = [
  {
    key: "global_policies",
    work_hours: { start: "08:00", end: "18:00", days: ["Mon", "Tue", "Wed", "Thu", "Fri"] },
    risk_threshold: 0.75,
    updated_at: new Date()
  },
  {
    key: "model_status",
    model_name: "IsolationForest",
    status: "unknown",
    precision: null,
    recall: null,
    f1_score: null,
    contamination: null,
    n_estimators: null,
    trained_at: null,
    last_execution_at: null,
    training_rows: null,
    message: null,
    updated_at: new Date()
  },
  {
    key: "retention_policy",
    retention_months: 12,
    updated_at: new Date()
  }
];

let inserted = 0;
for (const doc of defaults) {
  const exists = col.findOne({ key: doc.key });
  if (!exists) {
    col.insertOne(doc);
    print(`[seed-settings] Insertado: ${doc.key}`);
    inserted++;
  } else {
    print(`[seed-settings] Ya existe, se omite: ${doc.key}`);
  }
}

print(`[seed-settings] Completado. ${inserted} documentos insertados.`);
EOF
