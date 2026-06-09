import React, { useState, useEffect } from "react";
import { FiUser, FiMail, FiKey, FiShield, FiClock, FiLogOut, FiCopy, FiCheck, FiAlertCircle } from "react-icons/fi";
import TwoFactorSetupModal from "../common/TwoFactorSetupModal";
import { fetch2FAStatus, disable2FA } from "../services/api/index.ts";
import "./ProfileSlide.css";

function decodeToken() {
  try {
    const token = localStorage.getItem("token");
    if (!token) return null;
    const payload = JSON.parse(
      atob(token.split(".")[1].replace(/-/g, "+").replace(/_/g, "/"))
    );
    return { ...payload, _raw: token };
  } catch {
    return null;
  }
}

function formatExpiry(exp) {
  if (!exp) return "—";
  return new Date(exp * 1000).toLocaleString("es-ES", {
    day: "2-digit", month: "2-digit", year: "numeric",
    hour: "2-digit", minute: "2-digit",
  });
}

function ProfileField({ icon, label, value, mono = false }) {
  return (
    <div className="profile-slide-field">
      <span className="profile-slide-field__icon">{icon}</span>
      <div className="profile-slide-field__body">
        <span className="profile-slide-field__label">{label}</span>
        <span className={`profile-slide-field__value${mono ? " profile-slide-field__value--mono" : ""}`}>
          {value}
        </span>
      </div>
    </div>
  );
}

function DisableModal({ isOpen, onClose, onDisabled }) {
  const [codigo, setCodigo] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(null);

  function handleClose() {
    setCodigo("");
    setError(null);
    onClose();
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError(null);
    setCargando(true);
    try {
      await disable2FA(codigo);
      onDisabled?.();
      handleClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }

  if (!isOpen) return null;

  return (
    <div
      style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.70)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 9999 }}
      onClick={handleClose}
    >
      <div
        style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "16px", padding: "28px", width: "min(400px, 95vw)", position: "relative" }}
        onClick={(e) => e.stopPropagation()}
      >
        <h3 style={{ color: "#fff", fontSize: "15px", marginBottom: "12px" }}>Desactivar 2FA</h3>
        <p style={{ color: "#a1a1aa", fontSize: "13px", marginBottom: "20px" }}>
          Introduce el código actual de tu aplicación autenticadora para confirmar.
        </p>
        <form onSubmit={handleSubmit}>
          <input
            type="text"
            inputMode="numeric"
            pattern="\d{6}"
            maxLength={6}
            value={codigo}
            onChange={(e) => setCodigo(e.target.value.replace(/\D/g, ""))}
            placeholder="000000"
            autoFocus
            required
            style={{ width: "100%", background: "#09090b", color: "#fff", border: "1px solid #3f3f46", borderRadius: "8px", padding: "10px 12px", boxSizing: "border-box", fontSize: "20px", letterSpacing: "0.3em", textAlign: "center", marginBottom: "12px" }}
          />
          {error && (
            <div style={{ display: "flex", alignItems: "center", gap: "6px", color: "#ef4444", fontSize: "13px", marginBottom: "12px" }}>
              <FiAlertCircle size={14} /> {error}
            </div>
          )}
          <div style={{ display: "flex", gap: "8px" }}>
            <button type="button" onClick={handleClose} style={{ flex: 1, background: "transparent", color: "#a1a1aa", border: "1px solid #3f3f46", borderRadius: "8px", padding: "9px", cursor: "pointer", fontSize: "13px" }}>
              Cancelar
            </button>
            <button type="submit" disabled={cargando || codigo.length !== 6} style={{ flex: 1, background: "#ef4444", color: "#fff", border: "none", borderRadius: "8px", padding: "9px", cursor: "pointer", fontWeight: 600, fontSize: "13px", opacity: (cargando || codigo.length !== 6) ? 0.5 : 1 }}>
              {cargando ? "Desactivando..." : "Desactivar"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}

export default function ProfileSlide({ isOpen, onClose, onLogout }) {
  const [copied, setCopied] = useState(false);
  const [totpEnabled, setTotpEnabled] = useState(false);
  const [showSetupModal, setShowSetupModal] = useState(false);
  const [showDisableModal, setShowDisableModal] = useState(false);

  const payload = decodeToken();
  const username = payload?.sub || payload?.username || payload?.name || "Usuario";
  const email = payload?.email || "—";
  const role = payload?.role || (Array.isArray(payload?.roles) ? payload.roles[0] : null) || "—";
  const exp = payload?.exp;
  const rawToken = localStorage.getItem("token") || "";
  const tokenPreview = rawToken ? rawToken.slice(0, 28) + "…" : "—";

  useEffect(() => {
    if (!isOpen) return;
    fetch2FAStatus()
      .then((data) => setTotpEnabled(data.totp_enabled))
      .catch(() => {});
  }, [isOpen]);

  function handleCopyToken() {
    if (!rawToken) return;
    navigator.clipboard.writeText(rawToken).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  return (
    <>
      <div
        className={`profile-slide-backdrop ${isOpen ? "is-open" : ""}`}
        onClick={onClose}
      />
      <aside
        className={`profile-slide-panel ${isOpen ? "is-open" : ""}`}
        aria-label="Perfil de usuario"
      >
        <div className="profile-slide-header">
          <div className="profile-slide-avatar">
            {username.charAt(0).toUpperCase()}
          </div>
          <div className="profile-slide-header__info">
            <h2>{username}</h2>
            <span className="profile-slide-role-badge">{role}</span>
          </div>
          <button className="profile-slide-close" onClick={onClose} aria-label="Cerrar">
            ×
          </button>
        </div>

        <div className="profile-slide-body">
          <div className="profile-slide-section">
            <h3>Cuenta</h3>
            <ProfileField icon={<FiUser size={14} />} label="Usuario" value={username} />
            <ProfileField icon={<FiMail size={14} />} label="Correo" value={email} />
            <ProfileField icon={<FiShield size={14} />} label="Rol" value={role} />
          </div>

          <div className="profile-slide-section">
            <h3>Seguridad</h3>
            <div className="profile-slide-field">
              <span className="profile-slide-field__icon"><FiShield size={14} /></span>
              <div className="profile-slide-field__body" style={{ flex: 1 }}>
                <span className="profile-slide-field__label">Autenticación en dos pasos</span>
                <div style={{ display: "flex", alignItems: "center", justifyContent: "space-between", marginTop: "4px" }}>
                  <span style={{ fontSize: "12px", color: totpEnabled ? "#22c55e" : "#71717a", fontWeight: 600 }}>
                    {totpEnabled ? "● Activado" : "○ Desactivado"}
                  </span>
                  {totpEnabled ? (
                    <button
                      onClick={() => setShowDisableModal(true)}
                      style={{ background: "transparent", border: "1px solid #ef4444", color: "#ef4444", borderRadius: "6px", padding: "3px 10px", cursor: "pointer", fontSize: "11px", fontWeight: 600 }}
                    >
                      Desactivar
                    </button>
                  ) : (
                    <button
                      onClick={() => setShowSetupModal(true)}
                      style={{ background: "#6366f1", border: "none", color: "#fff", borderRadius: "6px", padding: "3px 10px", cursor: "pointer", fontSize: "11px", fontWeight: 600 }}
                    >
                      Activar
                    </button>
                  )}
                </div>
              </div>
            </div>
          </div>

          <div className="profile-slide-section">
            <h3>Sesión activa</h3>
            <ProfileField icon={<FiClock size={14} />} label="Expira" value={formatExpiry(exp)} />
            <div className="profile-slide-field">
              <span className="profile-slide-field__icon"><FiKey size={14} /></span>
              <div className="profile-slide-field__body">
                <span className="profile-slide-field__label">Token</span>
                <div className="profile-slide-token-row">
                  <span className="profile-slide-field__value profile-slide-field__value--mono">
                    {tokenPreview}
                  </span>
                  <button
                    className={`profile-slide-copy-btn ${copied ? "is-copied" : ""}`}
                    onClick={handleCopyToken}
                    aria-label="Copiar token"
                    title={copied ? "¡Copiado!" : "Copiar token"}
                  >
                    {copied ? <FiCheck size={13} /> : <FiCopy size={13} />}
                  </button>
                </div>
              </div>
            </div>
          </div>
        </div>

        <div className="profile-slide-footer">
          <button className="profile-slide-logout" onClick={onLogout}>
            <FiLogOut size={15} />
            Cerrar sesión
          </button>
        </div>
      </aside>

      <TwoFactorSetupModal
        isOpen={showSetupModal}
        onClose={() => setShowSetupModal(false)}
        onEnabled={() => setTotpEnabled(true)}
      />

      <DisableModal
        isOpen={showDisableModal}
        onClose={() => setShowDisableModal(false)}
        onDisabled={() => setTotpEnabled(false)}
      />
    </>
  );
}
