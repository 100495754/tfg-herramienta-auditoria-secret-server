import { useEffect, useState } from "react";
import "./Anomalies.css";
import AccessFrequencyChart from "./anomalies/FrequencyChart";
import DataTable from "./common/DataTable";
import SSButton from "./common/SSButton";
import { fetchAlerts, acknowledgeAlert, fetchFrequencyAccess } from "./services/api/index.ts";

import { FiAlertCircle, FiClock, FiUser, FiBox, FiEye, FiX } from "react-icons/fi";

// ── Modal de detalle de alerta ──────────────────────────────

function AlertDetailModal({ alert, onClose }) {
  if (!alert) return null;

  const riskScore = alert.analysis?.risk_score ?? 0;
  const riskColor = riskScore >= 0.9 ? "#ef4444" : riskScore >= 0.7 ? "#fbff2ddc" : "#22ee30e6";

  const field = (label, value) => (
    <div style={{ marginBottom: "10px" }}>
      <span style={{ color: "#71717a", fontSize: "11px", textTransform: "uppercase", letterSpacing: "0.08em" }}>{label}</span>
      <div style={{ color: "#e4e4e7", marginTop: "2px", wordBreak: "break-all" }}>{value || "N/D"}</div>
    </div>
  );

  return (
    <div
      style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.7)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 9999 }}
      onClick={onClose}
    >
      <div
        style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "16px", padding: "28px", width: "min(520px, 95vw)", maxHeight: "80vh", overflowY: "auto", position: "relative" }}
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          style={{ position: "absolute", top: "16px", right: "16px", background: "transparent", border: "none", color: "#71717a", cursor: "pointer", fontSize: "18px" }}
        >
          <FiX />
        </button>

        <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "20px" }}>
          <span style={{
            background: riskColor, color: "#09090b", fontWeight: 700, fontSize: "13px",
            padding: "4px 12px", borderRadius: "999px",
            textShadow: "none"
          }}>
            RIESGO: {(riskScore * 100).toFixed(0)}%
          </span>
          <span style={{ color: "#a1a1aa", fontSize: "13px" }}>
            {alert.status === "open" ? "🔴 Abierta" : "✅ Cerrada"}
          </span>
        </div>

        <h3 style={{ color: "#fff", marginBottom: "20px", fontSize: "16px" }}>
          {alert.event?.action || "Alerta de seguridad"}
        </h3>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "4px" }}>
          {field("Actor", alert.actor?.user?.name || alert.actor?.user?.display_name)}
          {field("IP", alert.actor?.ip)}
          {field("Acción", alert.event?.action)}
          {field("Categoría", alert.event?.category)}
          {field("Recurso", alert.resource?.name)}
          {field("Tipo de recurso", alert.resource?.type)}
          {field("Timestamp", alert.timestamp ? new Date(alert.timestamp).toLocaleString("es-ES") : "N/D")}
          {field("Anomalía IA", alert.analysis?.is_anomaly ? "Sí" : "No")}
        </div>

        {alert.event?.original_message && (
          <div style={{ marginTop: "16px" }}>
            <span style={{ color: "#71717a", fontSize: "11px", textTransform: "uppercase" }}>Mensaje original</span>
            <div style={{ color: "#a1a1aa", fontSize: "12px", marginTop: "4px", background: "#09090b", borderRadius: "8px", padding: "10px", fontFamily: "monospace", wordBreak: "break-all" }}>
              {alert.event.original_message}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Componente principal ────────────────────────────────────

export default function Anomalies() {
  const [alerts, setAlerts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [selectedIds, setSelectedIds] = useState(new Set());
  const [deleting, setDeleting] = useState(false);

  const [selectedAlert, setSelectedAlert] = useState(null);

  const [chartLabels, setChartLabels] = useState([]);
  const [chartValues, setChartValues] = useState([]);
  const [chartLoading, setChartLoading] = useState(true);

  useEffect(() => {
    loadAlerts();
    loadFrequencyChart();
  }, []);

  async function loadAlerts() {
    try {
      setLoading(true);
      setError(null);
      const data = await fetchAlerts("open");
      setAlerts(data.items || []);
    } catch (err) {
      setError(err?.message || "Error al cargar alertas");
    } finally {
      setLoading(false);
    }
  }

  async function loadFrequencyChart() {
    try {
      const data = await fetchFrequencyAccess();
      setChartLabels(data.labels);
      setChartValues(data.values);
    } catch {
      // gráfico opcional, no bloquea
    } finally {
      setChartLoading(false);
    }
  }

  function toggleSelect(id) {
    setSelectedIds((prev) => {
      const next = new Set(prev);
      if (next.has(id)) next.delete(id);
      else next.add(id);
      return next;
    });
  }

  function toggleSelectAll() {
    if (selectedIds.size === alerts.length) {
      setSelectedIds(new Set());
    } else {
      setSelectedIds(new Set(alerts.map((a) => a.id)));
    }
  }

  async function handleDeleteSelected() {
    if (selectedIds.size === 0) return;
    setDeleting(true);
    try {
      await Promise.all(
        [...selectedIds].map((id) => acknowledgeAlert(id, { status: "closed" }))
      );
      setSelectedIds(new Set());
      await loadAlerts();
    } catch (err) {
      alert(err?.message || "Error al cerrar alertas");
    } finally {
      setDeleting(false);
    }
  }

  const columnsTable = [
    {
      header: (
        <input
          type="checkbox"
          checked={alerts.length > 0 && selectedIds.size === alerts.length}
          onChange={toggleSelectAll}
          style={{ cursor: "pointer" }}
        />
      ),
      render: (row) => (
        <input
          type="checkbox"
          checked={selectedIds.has(row.id)}
          onChange={() => toggleSelect(row.id)}
          style={{ cursor: "pointer" }}
        />
      ),
    },
    {
      header: "TIMESTAMP",
      render: (row) => (
        <span style={{ display: "flex", gap: "8px", alignItems: "center", color: "#a1a1aa" }}>
          <FiClock />
          {row.timestamp ? new Date(row.timestamp).toLocaleString("es-ES") : "N/D"}
        </span>
      ),
    },
    {
      header: "ACTOR",
      render: (row) => (
        <span style={{ display: "flex", gap: "8px", alignItems: "center", color: "#e4e4e7" }}>
          <FiUser />
          {row.actor?.user?.name || row.actor?.ip || "Desconocido"}
        </span>
      ),
    },
    {
      header: "TIPO DE ALERTA",
      render: (row) => (
        <span style={{ display: "flex", gap: "8px", alignItems: "center", color: "#e4e4e7" }}>
          <FiAlertCircle />
          {row.event?.action || row.event?.category || "N/D"}
        </span>
      ),
    },
    {
      header: "FUENTE/RECURSO",
      render: (row) => (
        <span style={{ display: "flex", gap: "8px", alignItems: "center", color: "#e4e4e7" }}>
          <FiBox />
          {row.resource?.name || row.resource?.type || "N/D"}
        </span>
      ),
    },
    {
      header: "RIESGO",
      render: (row) => {
        const risk = row.analysis?.risk_score ?? 0;
        return (
          <span style={{
            display: "inline-flex", alignItems: "center", justifyContent: "center",
            minWidth: "44px", height: "28px", padding: "0 10px", borderRadius: "999px",
            background: risk >= 0.9 ? "#ef4444" : risk >= 0.7 ? "#fbff2ddc" : "#22ee30e6",
            color: "#eee", fontWeight: 700, fontSize: "14px",
            textShadow: "1px 1px 0 #000, -0.75px -0.75px 0 #000",
          }}>
            {risk.toFixed(2)}
          </span>
        );
      },
    },
    {
      header: "ACCIONES",
      render: (row) => (
        <button
          onClick={() => setSelectedAlert(row)}
          style={{ background: "transparent", border: "none", color: "#22c55e", fontWeight: 700, cursor: "pointer", display: "flex", alignItems: "center", gap: "4px" }}
        >
          <FiEye /> Ver Detalles
        </button>
      ),
    },
  ];

  return (
    <>
      <AccessFrequencyChart
        title="Frecuencia de Accesos por hora"
        labels={chartLoading ? [] : chartLabels}
        values={chartLoading ? [] : chartValues}
      />

      {error && <div className="anomalies-chart-error">{error}</div>}

      {loading ? (
        <p style={{ color: "#a1a1aa", padding: "16px" }}>Cargando alertas...</p>
      ) : (
        <DataTable
          titulo={`Alertas abiertas (${alerts.length})`}
          columns={columnsTable}
          data={alerts}
        />
      )}

      <div className="button-footer">
        <SSButton
          variant="danger"
          onClick={handleDeleteSelected}
          disabled={selectedIds.size === 0 || deleting}
        >
          {deleting ? "Cerrando..." : `Cerrar seleccionadas (${selectedIds.size})`}
        </SSButton>
      </div>

      <AlertDetailModal alert={selectedAlert} onClose={() => setSelectedAlert(null)} />
    </>
  );
}