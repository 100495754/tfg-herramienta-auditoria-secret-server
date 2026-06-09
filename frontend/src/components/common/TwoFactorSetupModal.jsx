import { useState, useEffect } from "react";
import { FiX, FiShield, FiCheck, FiAlertCircle } from "react-icons/fi";
import { setup2FA, enable2FA } from "../services/api/index.ts";

const overlay = {
  position: "fixed", inset: 0,
  background: "rgba(0,0,0,0.70)",
  display: "flex", alignItems: "center", justifyContent: "center",
  zIndex: 9999,
};

const panel = {
  background: "#18181b",
  border: "1px solid #27272a",
  borderRadius: "16px",
  padding: "28px",
  width: "min(440px, 95vw)",
  position: "relative",
};

const inputStyle = {
  width: "100%",
  background: "#09090b",
  color: "#fff",
  border: "1px solid #3f3f46",
  borderRadius: "8px",
  padding: "12px",
  boxSizing: "border-box",
  fontSize: "22px",
  letterSpacing: "0.35em",
  textAlign: "center",
  marginBottom: "16px",
};

const btnPrimary = {
  width: "100%",
  background: "#6366f1",
  color: "#fff",
  border: "none",
  borderRadius: "8px",
  padding: "10px",
  cursor: "pointer",
  fontWeight: 600,
  fontSize: "14px",
};

const btnSecondary = {
  width: "100%",
  background: "transparent",
  color: "#a1a1aa",
  border: "1px solid #3f3f46",
  borderRadius: "8px",
  padding: "10px",
  cursor: "pointer",
  fontSize: "14px",
  marginTop: "8px",
};

export default function TwoFactorSetupModal({ isOpen, onClose, onEnabled }) {
  const [paso, setPaso] = useState(1);
  const [secret, setSecret] = useState("");
  const [qrImage, setQrImage] = useState("");
  const [codigo, setCodigo] = useState("");
  const [cargando, setCargando] = useState(false);
  const [error, setError] = useState(null);

  useEffect(() => {
    if (!isOpen) return;
    setPaso(1);
    setCodigo("");
    setError(null);
    setCargando(true);

    setup2FA()
      .then((data) => {
        setSecret(data.secret);
        setQrImage(data.qr_image_base64);
      })
      .catch((err) => setError(err.message))
      .finally(() => setCargando(false));
  }, [isOpen]);

  async function handleVerificar(e) {
    e.preventDefault();
    setError(null);
    setCargando(true);
    try {
      await enable2FA(secret, codigo);
      onEnabled?.();
      onClose();
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }

  if (!isOpen) return null;

  return (
    <div style={overlay} onClick={onClose}>
      <div style={panel} onClick={(e) => e.stopPropagation()}>
        <button
          onClick={onClose}
          style={{ position: "absolute", top: "16px", right: "16px", background: "transparent", border: "none", color: "#71717a", cursor: "pointer", fontSize: "18px" }}
        >
          <FiX />
        </button>

        <div style={{ display: "flex", alignItems: "center", gap: "10px", marginBottom: "20px" }}>
          <FiShield size={20} color="#6366f1" />
          <h3 style={{ color: "#fff", fontSize: "16px", margin: 0 }}>
            Activar autenticación en dos pasos
          </h3>
        </div>

        {cargando && paso === 1 && (
          <p style={{ color: "#a1a1aa", textAlign: "center" }}>Generando código QR...</p>
        )}

        {!cargando && paso === 1 && (
          <>
            <p style={{ color: "#a1a1aa", fontSize: "13px", marginBottom: "16px" }}>
              Escanea el código QR con tu aplicación autenticadora (Google Authenticator, Microsoft Authenticator, Authy, etc.).
            </p>

            {qrImage && (
              <div style={{ textAlign: "center", marginBottom: "16px" }}>
                <img
                  src={qrImage}
                  alt="Código QR para 2FA"
                  style={{ width: "180px", height: "180px", borderRadius: "8px", background: "#fff", padding: "8px" }}
                />
              </div>
            )}

            <p style={{ color: "#71717a", fontSize: "12px", marginBottom: "4px" }}>
              ¿No puedes escanear? Introduce este código manualmente:
            </p>
            <code style={{ display: "block", background: "#09090b", border: "1px solid #3f3f46", borderRadius: "6px", padding: "8px 12px", color: "#a78bfa", fontSize: "13px", letterSpacing: "0.1em", marginBottom: "20px", wordBreak: "break-all" }}>
              {secret}
            </code>

            <button style={btnPrimary} onClick={() => { setPaso(2); setError(null); }}>
              Siguiente: verificar código
            </button>
          </>
        )}

        {paso === 2 && (
          <form onSubmit={handleVerificar}>
            <p style={{ color: "#a1a1aa", fontSize: "13px", marginBottom: "16px" }}>
              Introduce el código de 6 dígitos que aparece ahora en tu aplicación para confirmar la configuración.
            </p>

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
              style={inputStyle}
            />

            {error && (
              <div style={{ display: "flex", alignItems: "center", gap: "6px", color: "#ef4444", fontSize: "13px", marginBottom: "12px" }}>
                <FiAlertCircle size={14} />
                {error}
              </div>
            )}

            <button
              type="submit"
              style={{ ...btnPrimary, opacity: (cargando || codigo.length !== 6) ? 0.5 : 1 }}
              disabled={cargando || codigo.length !== 6}
            >
              {cargando ? "Verificando..." : (
                <span style={{ display: "flex", alignItems: "center", justifyContent: "center", gap: "6px" }}>
                  <FiCheck size={14} /> Activar 2FA
                </span>
              )}
            </button>

            <button type="button" style={btnSecondary} onClick={() => setPaso(1)}>
              Volver al QR
            </button>
          </form>
        )}
      </div>
    </div>
  );
}
