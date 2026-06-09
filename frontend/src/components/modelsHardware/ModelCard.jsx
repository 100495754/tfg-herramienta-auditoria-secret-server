import React from "react";
import "./ModelCard.css";
import { FiChevronUp } from "react-icons/fi";
import SSButton from "../common/SSButton";

function MetricBadge({ label, value }) {
  return (
    <div className="model-card__metric-row">
      <span className="model-card__metric-label">{label}</span>
      <span className="model-card__metric-badge">{value}</span>
    </div>
  );
}

function StatusBadge({ status }) {
  return (
    <span className={`model-card__status model-card__status--${status.toLowerCase()}`}>
      <span className="model-card__status-dot"></span>
      {status}
    </span>
  );
}

function MiniTrend() {
  return (
    <div className="model-card__trend">
      <svg viewBox="0 0 120 48" preserveAspectRatio="none" className="model-card__trend-svg">
        <defs>
          <linearGradient id="trendFill" x1="0" x2="0" y1="0" y2="1">
            <stop offset="0%" stopColor="rgba(59,130,246,0.55)" />
            <stop offset="100%" stopColor="rgba(37,99,235,0.05)" />
          </linearGradient>
        </defs>
        <path
          d="M0,30 C18,28 30,24 45,22 C62,20 75,23 90,22 C102,21 112,18 120,17 L120,48 L0,48 Z"
          fill="url(#trendFill)"
        />
        <path
          d="M0,30 C18,28 30,24 45,22 C62,20 75,23 90,22 C102,21 112,18 120,17"
          fill="none"
          stroke="#2d5bff"
          strokeWidth="2.5"
        />
      </svg>
    </div>
  );
}

function ActionButton({ children, variant = "secondary", onClick }) {
  return (
    <button
      type="button"
      className={`model-card__action model-card__action--${variant}`}
      onClick={onClick}
    >
      {children}
    </button>
  );
}

export default function ModelCard({
  modelName,
  status = "Deployed",
  version,
  lastTrainingDate,
  metrics = {},
  driftScore,
  showTrend = true,
  onTrain,
  onTest,
  onMetrics,
}) {
  return (
    <article className="model-card">
      <div className="model-card__header">
        <div className="model-card__header-left">
          <h3 className="model-card__title">{modelName}</h3>
          <div className="model-card__meta">
            <StatusBadge status={status} />
            <span className="model-card__version">Versión: {version}</span>
          </div>
        </div>

        <button className="model-card__collapse-btn" type="button" aria-label="Contraer">
          <FiChevronUp />
        </button>
      </div>

      <div className="model-card__content">
        <div className="model-card__block">
          <p className="model-card__section-title">
            Último Entrenamiento ({lastTrainingDate}):
          </p>

          <div className="model-card__metrics">
            {metrics.precision && <MetricBadge label="Precision:" value={metrics.precision} />}
            {metrics.recall && <MetricBadge label="Recall:" value={metrics.recall} />}
            {metrics.f1 && <MetricBadge label="F1-Score:" value={metrics.f1} />}
          </div>
        </div>

        <div className="model-card__block">
          <div className="model-card__metric-row">
            <span className="model-card__metric-label">Score de Drift:</span>
            <span className="model-card__metric-badge">{driftScore}</span>
          </div>

          <div className="model-card__trend-wrap">
            <span className="model-card__metric-label">Rendimiento:</span>
            {showTrend && <MiniTrend />}
          </div>
        </div>

        <div className="model-card__actions">
          <SSButton variant="outline" onClick={onTrain}>Entrenar</SSButton>
          <SSButton variant="outline" disabled title="Próximamente: test de predicción manual">Probar</SSButton>
          <SSButton onClick={onMetrics}>Ver Métricas</SSButton>
        </div>
      </div>
    </article>
  );
}