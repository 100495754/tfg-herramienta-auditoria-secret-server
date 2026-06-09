import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { verify2FA } from './services/api/index.ts';
import './Login.css';

const API_URL = import.meta.env.VITE_API_URL

export default function Login() {
  const [usuario, setUsuario] = useState('');
  const [password, setPassword] = useState('');
  const [error, setError] = useState(null);
  const [cargando, setCargando] = useState(false);

  const [paso, setPaso] = useState('credenciales'); // 'credenciales' | '2fa'
  const [tempToken, setTempToken] = useState('');
  const [codigo2fa, setCodigo2fa] = useState('');

  const navigate = useNavigate();

  async function handleSubmit(event) {
    event.preventDefault();
    setCargando(true);
    setError(null);

    try {
      const res = await fetch(`${API_URL}/login`, {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: new URLSearchParams({ username: usuario, password }),
      });

      const datos = await res.json();

      if (!res.ok) {
        throw new Error(datos.detail || `Error ${res.status}`);
      }

      if (datos.requires_2fa) {
        setTempToken(datos.temp_token);
        setPaso('2fa');
        return;
      }

      localStorage.setItem("token", datos.access_token);
      localStorage.setItem("refresh_token", datos.refresh_token);
      navigate('/home');

    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }

  async function handle2FASubmit(event) {
    event.preventDefault();
    setCargando(true);
    setError(null);

    try {
      const datos = await verify2FA(tempToken, codigo2fa);
      localStorage.setItem("token", datos.access_token);
      localStorage.setItem("refresh_token", datos.refresh_token);
      navigate('/home');
    } catch (err) {
      setError(err.message);
    } finally {
      setCargando(false);
    }
  }

  function volverAlLogin() {
    setPaso('credenciales');
    setTempToken('');
    setCodigo2fa('');
    setError(null);
  }

  return (
    <div className="login-page">
      <div className="login-book">

        {/* ── Panel izquierdo ── */}
        <div className="book-left">
          <div className="book-left-inner">
            <div className="brand-icon">
              <img src="/public/icon-removebg-preview.png" alt="" />
            </div>

            <h1 className="brand-title">Secret Server<br/>Audit SIEM</h1>
            <p className="brand-tagline">Monitorización inteligente de amenazas en tiempo real para entornos críticos.</p>

          </div>

          {/* Decoración de fondo */}
          <div className="book-decoration">
            <div className="deco-circle deco-1"/>
            <div className="deco-circle deco-2"/>
            <div className="deco-grid"/>
          </div>
        </div>

        {/* ── Panel derecho: formulario ── */}
        <div className="book-right">
          <div className="form-wrapper">

            {paso === 'credenciales' ? (
              <>
                <h2 className="login-title">Iniciar sesión</h2>
                <form className="login-form" onSubmit={handleSubmit}>
                  <div className="form-group">
                    <label htmlFor="usuario">Correo electrónico / Usuario</label>
                    <input
                      id="usuario"
                      type="text"
                      value={usuario}
                      onChange={e => setUsuario(e.target.value)}
                      placeholder="ejemplo@empresa.com"
                      required
                    />
                  </div>

                  <div className="form-group">
                    <label htmlFor="password">Contraseña</label>
                    <input
                      id="password"
                      type="password"
                      value={password}
                      onChange={e => setPassword(e.target.value)}
                      placeholder="••••••••"
                      required
                    />
                  </div>

                  {error && <p className="login-error">{error}</p>}

                  <span className="forgot-password-link" style={{ cursor: "default", opacity: 0.4 }} title="Funcionalidad no disponible">¿Olvidaste tu contraseña?</span>

                  <button type="submit" className="primary-button" disabled={cargando}>
                    {cargando ? "Iniciando sesión..." : "Iniciar sesión"}
                  </button>
                </form>

                <div className="divider"><span>o</span></div>

                <button type="button" className="secondary-button" disabled title="Próximamente: SAML / OIDC" style={{ opacity: 0.5, cursor: "not-allowed" }}>
                  Iniciar con SSO (SAML / OIDC)
                </button>
              </>
            ) : (
              <>
                <h2 className="login-title">Verificación en dos pasos</h2>
                <p style={{ color: "#a1a1aa", fontSize: "14px", marginBottom: "24px" }}>
                  Abre tu aplicación autenticadora e introduce el código de 6 dígitos.
                </p>
                <form className="login-form" onSubmit={handle2FASubmit}>
                  <div className="form-group">
                    <label htmlFor="codigo2fa">Código de verificación</label>
                    <input
                      id="codigo2fa"
                      type="text"
                      inputMode="numeric"
                      pattern="\d{6}"
                      maxLength={6}
                      value={codigo2fa}
                      onChange={e => setCodigo2fa(e.target.value.replace(/\D/g, ''))}
                      placeholder="000000"
                      autoFocus
                      required
                      style={{ letterSpacing: "0.3em", textAlign: "center", fontSize: "20px" }}
                    />
                  </div>

                  {error && <p className="login-error">{error}</p>}

                  <button type="submit" className="primary-button" disabled={cargando || codigo2fa.length !== 6}>
                    {cargando ? "Verificando..." : "Verificar"}
                  </button>
                </form>

                <button
                  type="button"
                  className="secondary-button"
                  onClick={volverAlLogin}
                  style={{ marginTop: "12px" }}
                >
                  Volver al inicio de sesión
                </button>
              </>
            )}

            <p className="info-footer">
              Su sesión será monitoreada conforme a las políticas corporativas. Los intentos fallidos serán registrados.
            </p>
          </div>
        </div>

      </div>
    </div>
  );
}
