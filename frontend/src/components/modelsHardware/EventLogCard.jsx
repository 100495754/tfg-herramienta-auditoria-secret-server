import React from "react";
import "./EventLogCard.css";

function LogLine({ timestamp, message, type = "default" }) {
  return (
    <div className={`event-log-card__line event-log-card__line--${type}`}>
      <span className="event-log-card__timestamp">[{timestamp}]</span>
      <span className="event-log-card__message">{message}</span>
    </div>
  );
}

export default function EventLogCard({
  title = "Registro de Eventos",
  logs = [],
}) {
  return (
    <section className="event-log-card">
      <h3 className="event-log-card__title">{title}</h3>

      <div className="event-log-card__content">
        {logs.length > 0 ? (
          logs.map((log, index) => (
            <LogLine
              key={index}
              timestamp={log.timestamp}
              message={log.message}
              type={log.type}
            />
          ))
        ) : (
          <p className="event-log-card__empty">No hay eventos registrados.</p>
        )}
      </div>
    </section>
  );
}