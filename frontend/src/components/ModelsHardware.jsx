import "./ModelsHardware.css";
import { useEffect, useState } from "react";
import { FiX, FiCpu, FiPackage } from "react-icons/fi";
import { FaMicrochip } from "react-icons/fa";
import { BsCheckCircle, BsXCircle } from "react-icons/bs";

import SSButton from "./common/SSButton";
import Status from "./modelsHardware/Status";
import ModelCard from "./modelsHardware/ModelCard";
import EventLogCard from "./modelsHardware/EventLogCard";
import {
  fetchSystemHealth,
  fetchModelStatus,
  fetchSystemEvents,
  requestModelRetrain,
} from "./services/api/index.ts";

function MetricsModal({ modelStatus, onClose }) {
  if (!modelStatus) return null;

  const fmtPct = (v) => (v != null ? (v * 100).toFixed(1) + "%" : "N/D");

  const metric = (label, value, description) => (
    <div style={{ background: "#09090b", borderRadius: "10px", padding: "16px", textAlign: "center" }}>
      <div style={{ color: "#71717a", fontSize: "11px", textTransform: "uppercase", marginBottom: "6px" }}>{label}</div>
      <div style={{ color: "#22c55e", fontSize: "28px", fontWeight: 700 }}>{value}</div>
      {description && <div style={{ color: "#52525b", fontSize: "11px", marginTop: "4px" }}>{description}</div>}
    </div>
  );

  return (
    <div
      style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 9999 }}
      onClick={onClose}
    >
      <div
        style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "16px", padding: "28px", width: "min(520px, 95vw)", position: "relative" }}
        onClick={(e) => e.stopPropagation()}
      >
        <button onClick={onClose} style={{ position: "absolute", top: "16px", right: "16px", background: "transparent", border: "none", color: "#71717a", cursor: "pointer", fontSize: "18px" }}>
          <FiX />
        </button>
        <h3 style={{ color: "#fff", marginBottom: "20px", fontSize: "16px" }}>
          Métricas del modelo: {modelStatus.model_name || "IsolationForest"}
        </h3>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr 1fr", gap: "12px", marginBottom: "16px" }}>
          {metric("Precisión", fmtPct(modelStatus.precision), "Precision")}
          {metric("Recall", fmtPct(modelStatus.recall), "Sensibilidad")}
          {metric("F1 Score", fmtPct(modelStatus.f1_score), "Media armónica")}
        </div>
        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "12px" }}>
          {metric("Contaminación", fmtPct(modelStatus.contamination), "Tasa anomalías esperada")}
          {metric("N Estimadores", modelStatus.n_estimators ?? "N/D", "Árboles en el ensemble")}
        </div>
        {modelStatus.trained_at && (
          <p style={{ color: "#71717a", fontSize: "12px", marginTop: "16px", textAlign: "center" }}>
            Entrenado el {new Date(modelStatus.trained_at).toLocaleString("es-ES")}
            {modelStatus.training_rows ? ` · ${modelStatus.training_rows.toLocaleString("es-ES")} registros` : ""}
          </p>
        )}
      </div>
    </div>
  );
}

function SystemStatusBar({ title = "Estado del sistema", metricsData = [] }) {
  return (
    <div className="system-status-wrapper">
      <div className="system-status-wrapper__title">
        <h3>{title}</h3>
      </div>

      <div className="system-status-bar">
        {metricsData.map((metric, index) => (
          <Status key={index} {...metric} />
        ))}
      </div>
    </div>
  );
}

function buildServiceMetrics(serviceName, serviceData) {
  const isOk = serviceData?.status === "ok";
  const latency = serviceData?.latency_ms ?? 0;

  return [
    {
      icon: isOk ? BsCheckCircle : BsXCircle,
      label: "Estado",
      value: isOk ? 1 : 0,
      type: "status",
      color: isOk ? "#22c55e" : "#ef4444",
      text: isOk ? "OK" : "DOWN",
    },
    {
      icon: FiCpu,
      label: "Latencia",
      value: Math.round(latency),
      type: "count",
      suffix: " ms",
    },
    {
      icon: FiPackage,
      label: "Servicio",
      value: serviceName,
      type: "text",
    },
    {
      icon: FaMicrochip,
      label: "Detalle",
      value: serviceData?.detail || "Sin información",
      type: "text",
    },
  ];
}

function formatDate(value) {
  if (!value) return "N/D";

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "N/D";

  return date.toLocaleString("es-ES");
}

function mapModelStatusToCard(modelStatus) {
  if (!modelStatus) {
    return {
      modelName: "IsolationForest",
      status: "Unknown",
      version: "N/D",
      lastTrainingDate: "N/D",
      metrics: {
        precision: "N/D",
        recall: "N/D",
        f1: "N/D",
      },
      driftScore: "N/D",
    };
  }

  return {
    modelName: modelStatus.model_name || "IsolationForest",
    status: modelStatus.status || "unknown",
    version:
      modelStatus.n_estimators !== null && modelStatus.n_estimators !== undefined
        ? `n=${modelStatus.n_estimators}`
        : "N/D",
    lastTrainingDate: formatDate(modelStatus.trained_at),
    metrics: {
      precision:
        modelStatus.precision !== null && modelStatus.precision !== undefined
          ? String(modelStatus.precision)
          : "N/D",
      recall:
        modelStatus.recall !== null && modelStatus.recall !== undefined
          ? String(modelStatus.recall)
          : "N/D",
      f1:
        modelStatus.f1_score !== null && modelStatus.f1_score !== undefined
          ? String(modelStatus.f1_score)
          : "N/D",
    },
    driftScore:
      modelStatus.contamination !== null && modelStatus.contamination !== undefined
        ? String(modelStatus.contamination)
        : "N/D",
  };
}

function mapEventToLogItem(event) {
  const severityToType = {
    info: "success",
    warning: "warning",
    error: "error",
    critical: "error",
  };

  const source = event?.source || "unknown";
  const code = event?.code || "UNKNOWN";

  return {
    timestamp: formatDate(event?.timestamp),
    message: `[${source}] ${code} - ${event?.message || "Sin mensaje"}`,
    type: severityToType[event?.severity] || "warning",
  };
}

export default function ModelsHardware() {
  const [healthData, setHealthData] = useState(null);
  const [healthLoading, setHealthLoading] = useState(true);
  const [healthError, setHealthError] = useState(null);

  const [modelStatus, setModelStatus] = useState(null);
  const [modelLoading, setModelLoading] = useState(true);
  const [modelError, setModelError] = useState(null);
  const [trainLoading, setTrainLoading] = useState(false);

  const [eventLogs, setEventLogs] = useState([]);
  const [eventsLoading, setEventsLoading] = useState(true);
  const [eventsError, setEventsError] = useState(null);
  const [showMetrics, setShowMetrics] = useState(false);

  useEffect(() => {
    async function loadHealth() {
      try {
        setHealthLoading(true);
        setHealthError(null);

        const data = await fetchSystemHealth();
        setHealthData(data);
      } catch (error) {
        setHealthError(error.message || "Error cargando el estado del sistema");
      } finally {
        setHealthLoading(false);
      }
    }

    loadHealth();
  }, []);

  useEffect(() => {
    async function loadModelStatus() {
      try {
        setModelLoading(true);
        setModelError(null);

        const data = await fetchModelStatus();
        setModelStatus(data);
      } catch (error) {
        setModelError(error.message || "Error cargando el estado del modelo");
      } finally {
        setModelLoading(false);
      }
    }

    loadModelStatus();
  }, []);

  useEffect(() => {
    async function loadSystemEvents() {
      try {
        setEventsLoading(true);
        setEventsError(null);

        const data = await fetchSystemEvents(10);
        setEventLogs((data.items || []).map(mapEventToLogItem));
      } catch (error) {
        setEventsError(error.message || "Error cargando eventos del sistema");
      } finally {
        setEventsLoading(false);
      }
    }

    loadSystemEvents();
  }, []);

  const recolectorMetrics = buildServiceMetrics(
    "Recolector",
    healthData?.services?.rust
  );

  const mongoMetrics = buildServiceMetrics(
    "MongoDB",
    healthData?.services?.mongo
  );

  const analizadorMetrics = buildServiceMetrics(
    "Analizador",
    healthData?.services?.python
  );

  const modelCardData = mapModelStatusToCard(modelStatus);

  

  async function handleTrainModel() {
    try {
      setTrainLoading(true);
      await requestModelRetrain();
      const updatedModelStatus = await fetchModelStatus();
      setModelStatus(updatedModelStatus);
    } catch (error) {
      alert(error?.message || "No se pudo solicitar el reentrenamiento");
    } finally {
      setTrainLoading(false);
    }
  }

  return (
    <>
      <section className="models">
        <SystemStatusBar title="Recolector" metricsData={recolectorMetrics} />
        <SystemStatusBar title="MongoDB" metricsData={mongoMetrics} />
        <SystemStatusBar title="Analizador" metricsData={analizadorMetrics} />

        {healthError && <div className="rules-summary-error">{healthError}</div>}
        {modelError && <div className="rules-summary-error">{modelError}</div>}
        {eventsError && <div className="rules-summary-error">{eventsError}</div>}

        <ModelCard
          modelName={modelLoading ? "Cargando..." : modelCardData.modelName}
          status={modelLoading ? "loading" : modelCardData.status}
          version={modelLoading ? "..." : modelCardData.version}
          lastTrainingDate={modelLoading ? "..." : modelCardData.lastTrainingDate}
          metrics={
            modelLoading
              ? { precision: "...", recall: "...", f1: "..." }
              : modelCardData.metrics
          }
          driftScore={modelLoading ? "..." : modelCardData.driftScore}
          onTrain={handleTrainModel}
          onTest={null}
          onMetrics={() => setShowMetrics(true)}
        />

        <EventLogCard
          title="Registro de Eventos"
          logs={
            eventsLoading
              ? [{ timestamp: "...", message: "Cargando eventos...", type: "success" }]
              : eventLogs
          }
        />
      </section>

      {showMetrics && (
        <MetricsModal modelStatus={modelStatus} onClose={() => setShowMetrics(false)} />
      )}
    </>
  );
}