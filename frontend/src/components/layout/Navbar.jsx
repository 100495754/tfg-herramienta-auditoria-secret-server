import React from 'react';
import './NavBar.css';
import { FiBell } from 'react-icons/fi';

function getUserInitials() {
  try {
    const token = localStorage.getItem("token");
    if (!token) return "U";
    const payload = JSON.parse(atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/")));
    const sub = payload.sub || payload.username || payload.name || "";
    return sub.charAt(0).toUpperCase() || "U";
  } catch {
    return "U";
  }
}

export default function Navbar({ titulo, children, alertCount = 0, onBellClick, onAvatarClick }) {
  const initials = getUserInitials();

  return (
    <header className="top-navbar">
      <div className="navbar-izq">
        {titulo && <h2>{titulo}</h2>}
      </div>

      <div className="navbar-der">
        {children}

        <button
          className="notificaciones-btn"
          aria-label="Notificaciones"
          onClick={onBellClick}
          style={{ position: "relative" }}
        >
          <FiBell className="notificaciones-icono" />
          {alertCount > 0 && (
            <span
              className="notificaciones-badge"
              style={{
                position: "absolute", top: "-4px", right: "-4px",
                background: "#ef4444", color: "#fff", borderRadius: "999px",
                fontSize: "10px", fontWeight: 700, minWidth: "16px", height: "16px",
                display: "flex", alignItems: "center", justifyContent: "center", padding: "0 3px",
              }}
            >
              {alertCount > 99 ? "99+" : alertCount}
            </span>
          )}
        </button>

        <button
          className="avatar-btn"
          aria-label="Perfil de usuario"
          onClick={onAvatarClick}
        >
          <div className="avatar-contenedor">
            <div
              style={{
                width: "32px", height: "32px", borderRadius: "50%",
                background: "#22c55e", color: "#09090b", fontWeight: 700,
                fontSize: "14px", display: "flex", alignItems: "center", justifyContent: "center",
              }}
            >
              {initials}
            </div>
            <span className="estado-online"></span>
          </div>
        </button>
      </div>
    </header>
  );
}