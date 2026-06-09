#!/bin/bash
set -eu

echo ">> Seed de frequency_access en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const targetDb = db.getSiblingDB(process.env.MONGO_APP_DB);
const col = targetDb.getCollection("frequency_access");

if (col.findOne({ widget_id: "access_frequency" })) {
  print("[seed-frequency-access] Widget access_frequency ya existe, se omite.");
} else {
  col.insertOne({
    widget_id: "access_frequency",
    labels: [
      "00", "01", "02", "03", "04", "05",
      "06", "07", "08", "09", "10", "11",
      "12", "13", "14", "15", "16", "17",
      "18", "19", "20", "21", "22", "23"
    ],
    values: [
      4, 2, 1, 0.5, 1, 3,
      6, 9, 11, 8, 14, 17,
      19, 16, 21, 24, 22, 18,
      13, 9, 7, 5, 3, 2
    ],
    last_updated: new Date()
  });
  print("[seed-frequency-access] Insertado widget access_frequency.");
}
EOF