#!/bin/bash
set -eu

echo ">> Seed de dynamic_rules en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const targetDb = db.getSiblingDB(process.env.MONGO_APP_DB);
const col = targetDb.getCollection("dynamic_rules");

if (col.countDocuments() > 0) {
  print("[seed-rules] La colección ya tiene datos, se omite el seed.");
} else {
  const rules = [
    {
      rule_id: new ObjectId().toString(),
      name: "Multiple Failed Logins",
      field_to_check: "event.action",
      operator: "contains",
      target_value: "LOGIN FAILED",
      risk_score: 0.7,
      is_active: true,
      hit_count: 0,
      threshold: null
    },
    {
      rule_id: new ObjectId().toString(),
      name: "Secret Access After Hours",
      field_to_check: "event.action",
      operator: "==",
      target_value: "SECRET - VIEW",
      risk_score: 0.85,
      is_active: true,
      hit_count: 0,
      threshold: null
    },
    {
      rule_id: new ObjectId().toString(),
      name: "High Risk Score",
      field_to_check: "analysis.risk_score",
      operator: ">",
      target_value: 0.8,
      risk_score: 0.9,
      is_active: true,
      hit_count: 0,
      threshold: 0.8
    }
  ];

  col.insertMany(rules);
  print(`[seed-rules] Insertadas ${rules.length} reglas por defecto.`);
}
EOF
