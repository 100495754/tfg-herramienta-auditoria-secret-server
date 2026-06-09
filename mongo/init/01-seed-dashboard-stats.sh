#!/bin/bash
set -eu

echo ">> Seed de dashboard_stats en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const dbName = process.env.MONGO_APP_DB;
const targetDb = db.getSiblingDB(dbName);

const collectionName = "dashboard_stats";
const existingCollections = targetDb.getCollectionNames();

if (existingCollections.includes(collectionName)) {
  print(`La colección '${collectionName}' ya existe. Se omite el seed.`);
} else {
  targetDb.createCollection(collectionName);
  print(`Colección creada: ${collectionName}`);

  targetDb.getCollection(collectionName).insertMany([
    {
      widget_id: "main_metrics",
      last_updated: new Date("2026-03-22T17:57:59.500Z"),
      metrics: {
        total_secret_accesses: {
          value: 21550,
          trend_percentage: 25,
          trend_direction: "up"
        },
        anomalies_detected: {
          value: 142,
          trend_percentage: 63,
          trend_direction: "up"
        },
        out_of_hours_accesses: {
          value: 215,
          trend_percentage: 18,
          trend_direction: "up"
        },
        average_risk_score: {
          value: 0.85,
          trend_percentage: 15,
          trend_direction: "up"
        }
      }
    },
    {
      widget_id: "risk_score_trend",
      data: [0.15, 0.22, 0.85, 0.4, 0.65, 0.92, 0.3],
      labels: ["00:00", "04:00", "08:00", "12:00", "16:00", "20:00", "24:00"],
      last_updated: new Date("2026-03-22T17:59:00.500Z")
    },
    {
      widget_id: "risk_per_category",
      data: [45, 30, 15, 10],
      labels: ["Authentication", "Secret Access", "Privilege Escalation", "System Health"],
      last_updated: new Date("2026-03-22T17:59:17.910Z")
    },
    {
      widget_id: "recent_high_risk",
      last_updated: new Date("2026-03-22T17:59:25.371Z"),
      logs: [
        {
          time: "2026-03-22 18:30",
          actor: "admin_svc_01",
          action: "SECRET - VIEW",
          resource: "prod-db-root",
          risk: "Low"
        },
        {
          time: "2026-03-22 18:15",
          actor: "hacker.demo",
          action: "USER - LOGIN FAILED",
          resource: "Azure_Portal",
          risk: "High"
        },
        {
          time: "2026-03-22 17:50",
          actor: "jsmith",
          action: "POLICY - EDIT",
          resource: "Default_Policy",
          risk: "High"
        },
        {
          time: "2026-03-22 16:20",
          actor: "svc_sql",
          action: "SECRET - CHECKOUT",
          resource: "sql-admin-pass",
          risk: "Medium"
        }
      ]
    }
  ]);

  print("Insertados 4 documentos en dashboard_stats.");
}
EOF