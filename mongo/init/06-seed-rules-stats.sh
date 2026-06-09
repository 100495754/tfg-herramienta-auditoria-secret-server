#!/bin/bash
set -eu

echo ">> Seed de rules_stats en DB: ${MONGO_APP_DB}"

mongosh --quiet \
  --authenticationDatabase admin \
  -u "${MONGO_INITDB_ROOT_USERNAME}" \
  -p "${MONGO_INITDB_ROOT_PASSWORD}" <<'EOF'
const targetDb = db.getSiblingDB(process.env.MONGO_APP_DB);
const col = targetDb.getCollection("rules_stats");

if (col.findOne({ widget_id: "summary_metrics" })) {
  print("[seed-rules-stats] Widget summary_metrics ya existe, se omite.");
} else {
  col.insertOne({
    widget_id: "summary_metrics",
    metrics: {
      alerts_triggered_7d: {
        label: "Alertas activadas (7d)",
        value: "47",
        subtitle: "Últimos 7 días",
        trend_percentage: 12.5,
        trend_direction: "up"
      },
      active_rules: {
        label: "Reglas activas",
        value: "3",
        subtitle: "De 3 configuradas",
        trend_percentage: 0,
        trend_direction: "up"
      },
      critical_risk_detected: {
        label: "Alertas de riesgo crítico",
        value: "8",
        subtitle: "risk_score >= 0.9",
        trend_percentage: 5.2,
        trend_direction: "up"
      }
    },
    last_updated: new Date()
  });
  print("[seed-rules-stats] Insertado widget summary_metrics.");
}
EOF