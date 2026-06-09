import { useEffect, useMemo, useState } from "react";
import "./Settings.css";
import SSButton from "./common/SSButton";
import { FiX } from "react-icons/fi";
import {
  fetchUsersList,
  fetchWhitelist,
  fetchBlacklist,
  createBlacklistEntry,
  deleteBlacklistEntry,
  createWhitelistEntry,
  deleteWhitelistEntry,
  createUser,
  applyRetention,
  purgeAllLogs,
} from "./services/api/index.ts";

// ── Tabla genérica ──────────────────────────────────────────

function GenericTable({ columns, rows, emptyText = "No hay datos disponibles", tableClassName = "" }) {
  return (
    <div className={`settings-table ${tableClassName}`}>
      <div className="settings-table__head">
        {columns.map((column) => (
          <span key={column.key}>{column.label}</span>
        ))}
      </div>
      {rows.length === 0 ? (
        <div className="settings-table__empty">{emptyText}</div>
      ) : (
        rows.map((row) => (
          <div key={row.id} className="settings-table__row">
            {columns.map((column) => (
              <span key={column.key} className={column.className || ""}>
                {column.render ? column.render(row) : row[column.key]}
              </span>
            ))}
          </div>
        ))
      )}
    </div>
  );
}

// ── Badges ──────────────────────────────────────────────────

function UserStatusBadge({ active }) {
  return <span className={`badge ${active ? "badge--green" : "badge--gray"}`}>{active ? "Activo" : "Inactivo"}</span>;
}

function UserRoleBadge({ role }) {
  const normalized = String(role || "").toLowerCase();
  const colorClass = normalized.includes("admin") ? "badge--blue" : "badge--teal";
  return <span className={`badge ${colorClass}`}>{role || "Sin rol"}</span>;
}

function ListEntryTypeBadge({ type }) {
  const normalized = String(type || "").toLowerCase();
  let colorClass = "badge--teal";
  if (normalized === "ip") colorClass = "badge--blue";
  if (normalized === "user") colorClass = "badge--purple";
  if (normalized === "secret_name") colorClass = "badge--orange";
  return <span className={`badge ${colorClass}`}>{type || "N/D"}</span>;
}

function ErrorMessage({ message }) {
  if (!message) return null;
  return <div className="settings-error">{message}</div>;
}

// ── Modal slide genérico ────────────────────────────────────

function SlideModal({ title, isOpen, onClose, children }) {
  if (!isOpen) return null;
  return (
    <div
      style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.65)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 9999 }}
      onClick={onClose}
    >
      <div
        style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "16px", padding: "28px", width: "min(440px, 95vw)", position: "relative" }}
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          style={{ position: "absolute", top: "16px", right: "16px", background: "transparent", border: "none", color: "#71717a", cursor: "pointer", fontSize: "18px" }}
        >
          <FiX />
        </button>
        <h3 style={{ color: "#fff", marginBottom: "20px", fontSize: "16px" }}>{title}</h3>
        {children}
      </div>
    </div>
  );
}

function FormField({ label, type = "text", value, onChange, options, required }) {
  const style = { width: "100%", background: "#09090b", color: "#fff", border: "1px solid #3f3f46", borderRadius: "8px", padding: "10px 12px", marginBottom: "14px", boxSizing: "border-box" };
  return (
    <div>
      <label style={{ color: "#a1a1aa", fontSize: "12px", display: "block", marginBottom: "4px" }}>{label}</label>
      {type === "select" ? (
        <select value={value} onChange={(e) => onChange(e.target.value)} style={style} required={required}>
          {options.map((o) => <option key={o.value} value={o.value}>{o.label}</option>)}
        </select>
      ) : (
        <input type={type} value={value} onChange={(e) => onChange(e.target.value)} style={style} required={required} />
      )}
    </div>
  );
}

// ── Confirm dialog ──────────────────────────────────────────

function ConfirmDialog({ message, onConfirm, onCancel }) {
  return (
    <div style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 10000 }}>
      <div style={{ background: "#18181b", border: "1px solid #3f3f46", borderRadius: "12px", padding: "24px", width: "min(380px, 95vw)" }}>
        <p style={{ color: "#e4e4e7", marginBottom: "20px" }}>{message}</p>
        <div style={{ display: "flex", gap: "10px", justifyContent: "flex-end" }}>
          <SSButton variant="outline" onClick={onCancel}>Cancelar</SSButton>
          <SSButton variant="danger" onClick={onConfirm}>Confirmar</SSButton>
        </div>
      </div>
    </div>
  );
}

// ── BLACKLIST ───────────────────────────────────────────────

export function Blacklist() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [form, setForm] = useState({ value: "", type: "IP", reason: "" });
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState(null);

  useEffect(() => { loadBlacklist(); }, []);

  async function loadBlacklist() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchBlacklist();
      setItems(response.items || []);
    } catch (err) {
      setError(err.message || "Error cargando blacklist");
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate(e) {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await createBlacklistEntry(form);
      setIsModalOpen(false);
      setForm({ value: "", type: "IP", reason: "" });
      await loadBlacklist();
    } catch (err) {
      setFormError(err.message || "Error al crear entrada");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("¿Eliminar esta entrada de la blacklist?")) return;
    try {
      await deleteBlacklistEntry(id);
      await loadBlacklist();
    } catch (err) {
      alert(err.message || "Error al eliminar");
    }
  }

  const columns = [
    { key: "entity_value", label: "Valor", className: "table-name", render: (row) => row.entity_value || "N/D" },
    { key: "entity_type", label: "Tipo", render: (row) => <ListEntryTypeBadge type={row.entity_type} /> },
    { key: "reason", label: "Motivo", render: (row) => row.reason || "Sin motivo" },
    { key: "created_by", label: "Creado por", render: (row) => row.created_by || "N/D" },
    {
      key: "actions", label: "", render: (row) => (
        <button onClick={() => handleDelete(row.id)} style={{ background: "transparent", border: "1px solid #ef4444", color: "#ef4444", borderRadius: "6px", padding: "2px 8px", cursor: "pointer", fontSize: "12px" }}>
          Eliminar
        </button>
      ),
    },
  ];

  return (
    <div className="settings-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Blacklist</h3>
          <p className="card-subtitle">Define usuarios / IPs / secretos que deben generar una alerta en cada uso</p>
        </div>
      </div>
      <div className="card-actions">
        <SSButton onClick={() => setIsModalOpen(true)}>Añadir regla</SSButton>
      </div>
      <ErrorMessage message={error} />
      <GenericTable columns={columns} rows={loading ? [] : items} emptyText={loading ? "Cargando..." : "No hay entradas en blacklist"} tableClassName="settings-table--security" />

      <SlideModal title="Añadir a Blacklist" isOpen={isModalOpen} onClose={() => setIsModalOpen(false)}>
        <form onSubmit={handleCreate}>
          <FormField label="Valor (IP, usuario o nombre de secreto)" value={form.value} onChange={(v) => setForm((f) => ({ ...f, value: v }))} required />
          <FormField label="Tipo" type="select" value={form.type} onChange={(v) => setForm((f) => ({ ...f, type: v }))}
            options={[{ value: "IP", label: "IP" }, { value: "USER", label: "Usuario" }, { value: "SECRET_NAME", label: "Nombre de secreto" }]} />
          <FormField label="Motivo" value={form.reason} onChange={(v) => setForm((f) => ({ ...f, reason: v }))} required />
          {formError && <p style={{ color: "#ef4444", fontSize: "13px", marginBottom: "12px" }}>{formError}</p>}
          <div style={{ display: "flex", gap: "10px", justifyContent: "flex-end" }}>
            <SSButton variant="outline" onClick={() => setIsModalOpen(false)}>Cancelar</SSButton>
            <SSButton type="submit" disabled={saving}>{saving ? "Guardando..." : "Crear"}</SSButton>
          </div>
        </form>
      </SlideModal>
    </div>
  );
}

// ── WHITELIST ───────────────────────────────────────────────

export function Whitelist() {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [form, setForm] = useState({ value: "", type: "IP", reason: "" });
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState(null);

  useEffect(() => { loadWhitelist(); }, []);

  async function loadWhitelist() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchWhitelist();
      setItems(response.items || []);
    } catch (err) {
      setError(err.message || "Error cargando whitelist");
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate(e) {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await createWhitelistEntry(form);
      setIsModalOpen(false);
      setForm({ value: "", type: "IP", reason: "" });
      await loadWhitelist();
    } catch (err) {
      setFormError(err.message || "Error al crear entrada");
    } finally {
      setSaving(false);
    }
  }

  async function handleDelete(id) {
    if (!window.confirm("¿Eliminar esta entrada de la whitelist?")) return;
    try {
      await deleteWhitelistEntry(id);
      await loadWhitelist();
    } catch (err) {
      alert(err.message || "Error al eliminar");
    }
  }

  const columns = [
    { key: "entity_value", label: "Valor", className: "table-name", render: (row) => row.entity_value || "N/D" },
    { key: "entity_type", label: "Tipo", render: (row) => <ListEntryTypeBadge type={row.entity_type} /> },
    { key: "reason", label: "Motivo", render: (row) => row.reason || "Sin motivo" },
    { key: "created_by", label: "Creado por", render: (row) => row.created_by || "N/D" },
    {
      key: "actions", label: "", render: (row) => (
        <button onClick={() => handleDelete(row.id)} style={{ background: "transparent", border: "1px solid #ef4444", color: "#ef4444", borderRadius: "6px", padding: "2px 8px", cursor: "pointer", fontSize: "12px" }}>
          Eliminar
        </button>
      ),
    },
  ];

  return (
    <div className="settings-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Whitelist</h3>
          <p className="card-subtitle">Define usuarios / IPs / secretos exentos de alertas</p>
        </div>
      </div>
      <div className="card-actions">
        <SSButton onClick={() => setIsModalOpen(true)}>Añadir regla</SSButton>
      </div>
      <ErrorMessage message={error} />
      <GenericTable columns={columns} rows={loading ? [] : items} emptyText={loading ? "Cargando..." : "No hay entradas en whitelist"} tableClassName="settings-table--security" />

      <SlideModal title="Añadir a Whitelist" isOpen={isModalOpen} onClose={() => setIsModalOpen(false)}>
        <form onSubmit={handleCreate}>
          <FormField label="Valor (IP, usuario o nombre de secreto)" value={form.value} onChange={(v) => setForm((f) => ({ ...f, value: v }))} required />
          <FormField label="Tipo" type="select" value={form.type} onChange={(v) => setForm((f) => ({ ...f, type: v }))}
            options={[{ value: "IP", label: "IP" }, { value: "USER", label: "Usuario" }, { value: "SECRET_NAME", label: "Nombre de secreto" }]} />
          <FormField label="Motivo" value={form.reason} onChange={(v) => setForm((f) => ({ ...f, reason: v }))} required />
          {formError && <p style={{ color: "#ef4444", fontSize: "13px", marginBottom: "12px" }}>{formError}</p>}
          <div style={{ display: "flex", gap: "10px", justifyContent: "flex-end" }}>
            <SSButton variant="outline" onClick={() => setIsModalOpen(false)}>Cancelar</SSButton>
            <SSButton type="submit" disabled={saving}>{saving ? "Guardando..." : "Crear"}</SSButton>
          </div>
        </form>
      </SlideModal>
    </div>
  );
}

// ── ADMINISTRADORES ─────────────────────────────────────────

export function Administradores() {
  const [users, setUsers] = useState([]);
  const [showInactive, setShowInactive] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);
  const [isModalOpen, setIsModalOpen] = useState(false);
  const [form, setForm] = useState({ username: "", email: "", password: "", role: "viewer" });
  const [saving, setSaving] = useState(false);
  const [formError, setFormError] = useState(null);

  useEffect(() => { loadUsers(); }, []);

  async function loadUsers() {
    try {
      setLoading(true);
      setError(null);
      const response = await fetchUsersList();
      setUsers(response.items || []);
    } catch (err) {
      setError(err.message || "Error cargando usuarios");
    } finally {
      setLoading(false);
    }
  }

  async function handleCreate(e) {
    e.preventDefault();
    setSaving(true);
    setFormError(null);
    try {
      await createUser(form);
      setIsModalOpen(false);
      setForm({ username: "", email: "", password: "", role: "viewer" });
      await loadUsers();
    } catch (err) {
      setFormError(err.message || "Error al crear usuario");
    } finally {
      setSaving(false);
    }
  }

  const filteredUsers = useMemo(
    () => (showInactive ? users : users.filter((u) => u.is_active !== false)),
    [users, showInactive]
  );

  const columns = [
    { key: "username", label: "Nombre", className: "table-name" },
    { key: "email", label: "Email", className: "table-email", render: (row) => row.email || "Sin email" },
    { key: "role", label: "Rol", render: (row) => <UserRoleBadge role={row.role} /> },
    { key: "is_active", label: "Estado", render: (row) => <UserStatusBadge active={row.is_active !== false} /> },
  ];

  return (
    <div className="settings-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Administradores de la herramienta</h3>
          <p className="card-subtitle">Controla qué usuarios tienen acceso a la herramienta de auditoría</p>
        </div>
      </div>
      <div className="card-actions">
        <SSButton variant="outline" onClick={() => setShowInactive((p) => !p)}>
          {showInactive ? "Ocultar inactivos" : "Mostrar inactivos"}
        </SSButton>
        <SSButton onClick={() => setIsModalOpen(true)}>Crear Usuario</SSButton>
      </div>
      <ErrorMessage message={error} />
      <GenericTable columns={columns} rows={loading ? [] : filteredUsers} emptyText={loading ? "Cargando..." : "No hay usuarios"} tableClassName="settings-table--users" />

      <SlideModal title="Crear nuevo usuario" isOpen={isModalOpen} onClose={() => setIsModalOpen(false)}>
        <form onSubmit={handleCreate}>
          <FormField label="Nombre de usuario" value={form.username} onChange={(v) => setForm((f) => ({ ...f, username: v }))} required />
          <FormField label="Email" type="email" value={form.email} onChange={(v) => setForm((f) => ({ ...f, email: v }))} />
          <FormField label="Contraseña" type="password" value={form.password} onChange={(v) => setForm((f) => ({ ...f, password: v }))} required />
          <FormField label="Rol" type="select" value={form.role} onChange={(v) => setForm((f) => ({ ...f, role: v }))}
            options={[{ value: "viewer", label: "Viewer" }, { value: "admin", label: "Admin" }]} />
          {formError && <p style={{ color: "#ef4444", fontSize: "13px", marginBottom: "12px" }}>{formError}</p>}
          <div style={{ display: "flex", gap: "10px", justifyContent: "flex-end" }}>
            <SSButton variant="outline" onClick={() => setIsModalOpen(false)}>Cancelar</SSButton>
            <SSButton type="submit" disabled={saving}>{saving ? "Creando..." : "Crear"}</SSButton>
          </div>
        </form>
      </SlideModal>
    </div>
  );
}

// ── RETENCIÓN ───────────────────────────────────────────────

const RETENTION_OPTIONS = [
  { label: "3 Meses", value: 3 },
  { label: "6 Meses", value: 6 },
  { label: "1 Año", value: 12 },
  { label: "2 Años", value: 24 },
];

export function Retencion() {
  const [period, setPeriod] = useState(12);
  const [applying, setApplying] = useState(false);
  const [applyMsg, setApplyMsg] = useState(null);
  const [showConfirm, setShowConfirm] = useState(false);
  const [purging, setPurging] = useState(false);

  async function handleApply() {
    setApplying(true);
    setApplyMsg(null);
    try {
      await applyRetention(period);
      setApplyMsg(`Retención aplicada: ${RETENTION_OPTIONS.find((o) => o.value === period)?.label}`);
    } catch (err) {
      setApplyMsg(`Error: ${err.message || "No se pudo aplicar"}`);
    } finally {
      setApplying(false);
    }
  }

  async function handlePurge() {
    setShowConfirm(false);
    setPurging(true);
    try {
      const res = await purgeAllLogs();
      alert(`Eliminados ${res.deleted_records} registros correctamente.`);
    } catch (err) {
      alert(err.message || "Error al eliminar registros");
    } finally {
      setPurging(false);
    }
  }

  return (
    <div className="settings-card">
      <div className="card-header">
        <div>
          <h3 className="card-title">Retención de registros</h3>
          <p className="card-subtitle">Define cuánto tiempo se almacenarán los registros de logs.</p>
        </div>
      </div>
      <div className="retention-row">
        <label className="form-label">Período de Retención</label>
        <div className="select-wrapper">
          <select className="form-select" value={period} onChange={(e) => setPeriod(Number(e.target.value))}>
            {RETENTION_OPTIONS.map((o) => (
              <option key={o.value} value={o.value}>{o.label}</option>
            ))}
          </select>
          <span className="select-arrow">▾</span>
        </div>
        <SSButton onClick={handleApply} disabled={applying}>
          {applying ? "Aplicando..." : "Aplicar"}
        </SSButton>
      </div>
      {applyMsg && <p style={{ color: applyMsg.startsWith("Error") ? "#ef4444" : "#22c55e", fontSize: "13px", marginTop: "8px" }}>{applyMsg}</p>}
      <div className="danger-box">
        <p className="danger-title">Peligro</p>
        <p className="danger-text">
          La eliminación de registros de auditoría es irreversible y puede afectar el cumplimiento y la capacidad de investigación.
        </p>
        <SSButton variant="danger" onClick={() => setShowConfirm(true)} disabled={purging}>
          {purging ? "Eliminando..." : "Eliminar Todos los Registros de Auditoría"}
        </SSButton>
      </div>
      {showConfirm && (
        <ConfirmDialog
          message="¿Estás seguro? Esta acción eliminará TODOS los registros de auditoría y es irreversible."
          onConfirm={handlePurge}
          onCancel={() => setShowConfirm(false)}
        />
      )}
    </div>
  );
}

// ── Settings principal ──────────────────────────────────────

export default function Settings() {
  return (
    <div className="settings-page">
      <Blacklist />
      <Whitelist />
      <Administradores />
      <Retencion />
    </div>
  );
}