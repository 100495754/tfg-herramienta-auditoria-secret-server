import React from "react";
import { FiBell, FiAlertTriangle, FiChevronRight } from "react-icons/fi";
import "./AlertsSlide.css";

function formatTime(timestamp) {
  if (!timestamp) return "";
  const d = new Date(timestamp);
  return d.toLocaleString("es-ES", {
    day: "2-digit", month: "2-digit", hour: "2-digit", minute: "2-digit",
  });
}

function getRiskLevel(score) {
  if (score >= 0.85) return { label: "Crítico", color: "#ef4444" };
  if (score >= 0.65) return { label: "Alto", color: "#f97316" };
  if (score >= 0.4)  return { label: "Medio", color: "#eab308" };
  return { label: "Bajo", color: "#22c55e" };
}

function formatAlertSummary(alert) {
  const resourceName = alert.resource?.name || alert.resource?.type || "recurso desconocido";
  const eventAction = alert.event?.action || alert.event?.category || "Acceso";
  const score = alert.analysis?.risk_score ?? 0;
  const { label } = getRiskLevel(score);
  return `${label}: ${eventAction} en "${resourceName}"`;
}

export default function AlertsSlide({ isOpen, onClose, alerts = [], onNavigate }) {
  const sorted = [...alerts].sort(
    (a, b) => new Date(b.timestamp || 0) - new Date(a.timestamp || 0)
  );

  function handleItemClick() {
    onClose();
    onNavigate();
  }

  return (
    <>
      <div
        className={`alerts-slide-backdrop ${isOpen ? "is-open" : ""}`}
        onClick={onClose}
      />
      <aside
        className={`alerts-slide-panel ${isOpen ? "is-open" : ""}`}
        aria-label="Alertas recientes"
      >
        <div className="alerts-slide-header">
          <div className="alerts-slide-header__title">
            <FiBell size={18} />
            <h2>Alertas recientes</h2>
            {alerts.length > 0 && (
              <span className="alerts-slide-header__badge">{alerts.length}</span>
            )}
          </div>
          <button className="alerts-slide-close" onClick={onClose} aria-label="Cerrar">
            ×
          </button>
        </div>

        <div className="alerts-slide-body">
          {sorted.length === 0 ? (
            <div className="alerts-slide-empty">
              <FiAlertTriangle size={36} />
              <p>Sin alertas abiertas</p>
            </div>
          ) : (
            <ul className="alerts-slide-list">
              {sorted.map((alert) => {
                const score = alert.analysis?.risk_score ?? 0;
                const { color } = getRiskLevel(score);
                return (
                  <li
                    key={alert.id}
                    className="alerts-slide-item"
                    onClick={handleItemClick}
                    role="button"
                    tabIndex={0}
                    onKeyDown={(e) => e.key === "Enter" && handleItemClick()}
                  >
                    <span className="alerts-slide-item__dot" style={{ background: color }} />
                    <div className="alerts-slide-item__content">
                      <span className="alerts-slide-item__summary">
                        {formatAlertSummary(alert)}
                      </span>
                      <span className="alerts-slide-item__time">
                        {formatTime(alert.timestamp)}
                      </span>
                    </div>
                    <FiChevronRight className="alerts-slide-item__arrow" size={15} />
                  </li>
                );
              })}
            </ul>
          )}
        </div>

        <div className="alerts-slide-footer">
          <button className="alerts-slide-footer__btn" onClick={handleItemClick}>
            Ver todas las alertas
          </button>
        </div>
      </aside>
    </>
  );
}
