import "./Anomalies.css";
import { useCallback, useEffect, useRef, useState } from "react";
import { FiX, FiDownload } from "react-icons/fi";

import DataTable from "./common/DataTable";
import { fetchLogs, fetchLogById, exportLogsCSV } from "./services/api/index.ts";

const PAGE_SIZE = 25;

const TIME_RANGE_OPTIONS = [
  { label: "Últimos 10 min", value: "10m" },
  { label: "Últimos 30 min", value: "30m" },
  { label: "Última 1 hora", value: "1h" },
  { label: "Últimas 6 horas", value: "6h" },
  { label: "Últimas 12 horas", value: "12h" },
  { label: "Últimas 24 horas", value: "24h" },
  { label: "Últimos 3 días", value: "3d" },
  { label: "Últimos 7 días", value: "7d" },
];

const SEARCH_FIELDS = [
  { label: "Actor", value: "actor" },
  { label: "Recurso", value: "resource" },
  { label: "Acción", value: "action" },
];

// ── Modal de detalle de log ─────────────────────────────────

function LogDetailModal({ log, onClose }) {
  if (!log) return null;

  const field = (label, value) => (
    <div style={{ marginBottom: "10px" }}>
      <span style={{ color: "#71717a", fontSize: "11px", textTransform: "uppercase", letterSpacing: "0.08em" }}>{label}</span>
      <div style={{ color: "#e4e4e7", marginTop: "2px", wordBreak: "break-all" }}>{value ?? "N/D"}</div>
    </div>
  );

  const riskScore = log.analysis?.risk_score ?? 0;
  const riskColor = riskScore >= 0.9 ? "#ef4444" : riskScore >= 0.7 ? "#eab308" : "#22c55e";
  const actorName = log.actor?.user?.name || log.actor?.user?.display_name || log.actor?.name || log.actor?.display_name;
  const resourceType = log.resource?.type || log.resource?.resource_type;

  return (
    <div
      style={{ position: "fixed", inset: 0, background: "rgba(0,0,0,0.75)", display: "flex", alignItems: "center", justifyContent: "center", zIndex: 9999 }}
      onClick={onClose}
    >
      <div
        style={{ background: "#18181b", border: "1px solid #27272a", borderRadius: "16px", padding: "28px", width: "min(560px, 96vw)", maxHeight: "82vh", overflowY: "auto", position: "relative" }}
        onClick={(e) => e.stopPropagation()}
      >
        <button
          onClick={onClose}
          style={{ position: "absolute", top: "16px", right: "16px", background: "transparent", border: "none", color: "#71717a", cursor: "pointer", fontSize: "18px" }}
        >
          <FiX />
        </button>

        <div style={{ display: "flex", alignItems: "center", gap: "12px", marginBottom: "20px" }}>
          <span style={{ background: riskColor, color: "#09090b", fontWeight: 700, fontSize: "12px", padding: "3px 10px", borderRadius: "999px" }}>
            Riesgo: {(riskScore * 100).toFixed(0)}%
          </span>
          <span style={{ color: "#a1a1aa", fontSize: "12px" }}>
            {log.analysis?.is_anomaly ? "⚠️ Anomalía detectada" : "✅ Normal"}
          </span>
        </div>

        <h3 style={{ color: "#fff", marginBottom: "20px", fontSize: "15px" }}>
          Detalle de log
        </h3>

        <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "4px" }}>
          {field("Timestamp", log.timestamp ? new Date(log.timestamp).toLocaleString("es-ES") : null)}
          {field("Ingested at", log.ingested_at ? new Date(log.ingested_at).toLocaleString("es-ES") : null)}
          {field("Actor", actorName)}
          {field("IP", log.actor?.ip)}
          {field("Acción", log.event?.action)}
          {field("Categoría", log.event?.category)}
          {field("Severidad", log.event?.severity != null ? String(log.event.severity) : null)}
          {field("Recurso", log.resource?.name)}
          {field("Tipo recurso", resourceType)}
          {field("ID recurso", log.resource?.id)}
        </div>

        {log.event?.original_message && (
          <div style={{ marginTop: "16px" }}>
            <span style={{ color: "#71717a", fontSize: "11px", textTransform: "uppercase" }}>Mensaje original</span>
            <div style={{ color: "#a1a1aa", fontSize: "12px", marginTop: "4px", background: "#09090b", borderRadius: "8px", padding: "10px", fontFamily: "monospace", wordBreak: "break-all" }}>
              {log.event.original_message}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}

// ── Helpers ─────────────────────────────────────────────────

function formatTimestamp(value) {
  if (!value) return "-";
  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return value;
  return date.toLocaleString("es-ES", {
    year: "numeric", month: "2-digit", day: "2-digit",
    hour: "2-digit", minute: "2-digit", second: "2-digit",
  });
}

function mapBackendLogToTableRow(log) {
  const actorName = log.actor?.user?.display_name || log.actor?.user?.name || log.actor?.display_name || log.actor?.name || "Desconocido";
  const actorIp = log.actor?.ip || "-";
  const action = log.event?.action || "-";
  const resourceType = log.resource?.type || log.resource?.resource_type || "";
  const resourceName = log.resource?.name || "-";
  const resource = resourceType && resourceName ? `${resourceType}: ${resourceName}` : resourceName;
  const riskScore = log.analysis?.risk_score ?? 0;
  const status = log.analysis?.is_anomaly ? "Fail" : "Success";

  return {
    id: log.id,
    time: formatTimestamp(log.timestamp),
    actor: actorName,
    ip: actorIp,
    action,
    resource,
    status,
    risk: Math.round(riskScore * 100),
    raw: log,
  };
}

// ── Componente principal ────────────────────────────────────

export default function LogExplorer() {
  const [dataTable, setDataTable] = useState([]);
  const [page, setPage] = useState(1);
  const [hasMore, setHasMore] = useState(true);
  const [initialLoading, setInitialLoading] = useState(true);
  const [loadingMore, setLoadingMore] = useState(false);
  const [error, setError] = useState(null);

  const [timeRange, setTimeRange] = useState("24h");
  const [searchField, setSearchField] = useState("actor");
  const [searchInput, setSearchInput] = useState("");
  const [appliedSearch, setAppliedSearch] = useState("");

  const [inspectLog, setInspectLog] = useState(null);
  const [inspectLoading, setInspectLoading] = useState(false);
  const [exportLoading, setExportLoading] = useState(false);

  const sentinelRef = useRef(null);
  const isRequestInFlightRef = useRef(false);

  const loadLogs = useCallback(
    async ({ pageToLoad, reset = false, overrideFilters = null }) => {
      if (isRequestInFlightRef.current) return;
      try {
        isRequestInFlightRef.current = true;
        setError(null);
        if (pageToLoad === 1) setInitialLoading(true);
        else setLoadingMore(true);

        const effectiveTimeRange = overrideFilters?.timeRange ?? timeRange;
        const effectiveSearchField = overrideFilters?.searchField ?? searchField;
        const effectiveAppliedSearch = overrideFilters?.appliedSearch ?? appliedSearch;

        const requestParams = {
          page: pageToLoad,
          limit: PAGE_SIZE,
          time_range: effectiveTimeRange,
          search_field: effectiveAppliedSearch ? effectiveSearchField : undefined,
          search_value: effectiveAppliedSearch || undefined,
        };

        const response = await fetchLogs(requestParams);
        const items = response?.items || [];
        const mappedItems = items.map(mapBackendLogToTableRow);

        if (reset || pageToLoad === 1) {
          setDataTable(mappedItems);
        } else {
          setDataTable((prev) => [...prev, ...mappedItems]);
        }

        const totalPages = response?.total_pages ?? 0;
        const currentPage = response?.page ?? pageToLoad;
        setPage(currentPage);
        setHasMore(currentPage < totalPages);
      } catch (err) {
        setError(err.message || "Error cargando logs");
        setHasMore(false);
      } finally {
        isRequestInFlightRef.current = false;
        setInitialLoading(false);
        setLoadingMore(false);
      }
    },
    [timeRange, searchField, appliedSearch]
  );

  useEffect(() => {
    loadLogs({ pageToLoad: 1, reset: true });
  }, [loadLogs]);

  useEffect(() => {
    const node = sentinelRef.current;
    if (!node || !hasMore) return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (!entries[0]?.isIntersecting) return;
        if (initialLoading || loadingMore || !hasMore) return;
        loadLogs({ pageToLoad: page + 1 });
      },
      { root: null, rootMargin: "200px", threshold: 0 }
    );
    observer.observe(node);
    return () => observer.disconnect();
  }, [page, hasMore, initialLoading, loadingMore, loadLogs]);

  const applyFilters = async () => {
    const nextSearch = searchInput.trim();
    setAppliedSearch(nextSearch);
    setPage(1);
    setHasMore(true);
    await loadLogs({ pageToLoad: 1, reset: true, overrideFilters: { timeRange, searchField, appliedSearch: nextSearch } });
  };

  const clearSearch = async () => {
    setSearchInput("");
    setAppliedSearch("");
    setPage(1);
    setHasMore(true);
    await loadLogs({ pageToLoad: 1, reset: true, overrideFilters: { timeRange, searchField, appliedSearch: "" } });
  };

  async function handleInspect(row) {
    setInspectLoading(true);
    try {
      const res = await fetchLogById(row.id);
      setInspectLog(res.data ?? res);
    } catch (err) {
      alert(err?.message || "Error cargando detalle del log");
    } finally {
      setInspectLoading(false);
    }
  }

  async function handleExport() {
    setExportLoading(true);
    try {
      const params = {
        time_range: timeRange,
        search_field: appliedSearch ? searchField : undefined,
        search_value: appliedSearch || undefined,
      };
      const blob = await exportLogsCSV(params);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `logs_export_${new Date().toISOString().slice(0, 10)}.csv`;
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      alert(err?.message || "Error exportando logs");
    } finally {
      setExportLoading(false);
    }
  }

  const columnsTable = [
    {
      header: "Timestamp",
      render: (row) => <span style={{ color: "#e4e4e7", fontSize: "13px" }}>{row.time}</span>,
    },
    {
      header: "Actor",
      render: (row) => (
        <div style={{ display: "flex", flexDirection: "column" }}>
          <span style={{ color: "#fff", fontWeight: 600 }}>{row.actor}</span>
          <span style={{ color: "#a1a1aa", fontSize: "11px" }}>{row.ip}</span>
        </div>
      ),
    },
    {
      header: "Acción",
      render: (row) => <span style={{ color: "#e4e4e7" }}>{row.action}</span>,
    },
    {
      header: "Recurso",
      render: (row) => <span style={{ color: "#e4e4e7" }}>{row.resource}</span>,
    },
    {
      header: "Resultado",
      render: (row) => (
        <span style={{
          border: `1px solid ${row.status === "Success" ? "#22c55e" : "#ef4444"}`,
          color: row.status === "Success" ? "#22c55e" : "#ef4444",
          padding: "2px 12px", borderRadius: "12px", fontSize: "12px",
        }}>
          {row.status}
        </span>
      ),
    },
    {
      header: "Riesgo",
      render: (row) => (
        <span style={{
          display: "inline-flex", alignItems: "center", justifyContent: "center",
          width: "28px", height: "28px", borderRadius: "50%",
          background: row.risk > 70 ? "#ef4444" : "#22c55e",
          color: "#fff", fontWeight: 700, fontSize: "12px",
        }}>
          {row.risk}
        </span>
      ),
    },
    {
      header: "Acciones",
      render: (row) => (
        <div style={{ display: "flex", flexDirection: "column", gap: "4px", fontSize: "13px", fontWeight: 500 }}>
          <button
            onClick={() => handleInspect(row)}
            disabled={inspectLoading}
            style={{ background: "transparent", border: "none", color: "#22c55e", cursor: "pointer", textAlign: "left", padding: 0 }}
          >
            {inspectLoading ? "..." : "Inspect"}
          </button>
        </div>
      ),
    },
  ];

  return (
    <>
      {/* Barra de filtros */}
      <div style={{
        display: "flex", flexWrap: "wrap", gap: "12px", alignItems: "center",
        marginBottom: "16px", padding: "16px", border: "1px solid #27272a",
        borderRadius: "12px", background: "#09090b",
      }}>
        <select
          value={timeRange}
          onChange={(e) => { setTimeRange(e.target.value); setPage(1); setHasMore(true); }}
          style={{ background: "#18181b", color: "#fff", border: "1px solid #3f3f46", borderRadius: "8px", padding: "10px 12px" }}
        >
          {TIME_RANGE_OPTIONS.map((o) => (
            <option key={o.value} value={o.value}>{o.label}</option>
          ))}
        </select>

        <div style={{ display: "flex", gap: "8px" }}>
          {SEARCH_FIELDS.map((field) => {
            const active = searchField === field.value;
            return (
              <button
                key={field.value}
                type="button"
                onClick={() => setSearchField(field.value)}
                style={{
                  padding: "10px 14px", borderRadius: "8px",
                  border: active ? "1px solid #22c55e" : "1px solid #3f3f46",
                  background: active ? "rgba(34,197,94,0.12)" : "#18181b",
                  color: "#fff", cursor: "pointer", fontWeight: 600,
                }}
              >
                {field.label}
              </button>
            );
          })}
        </div>

        <input
          type="text"
          value={searchInput}
          onChange={(e) => setSearchInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter") applyFilters(); }}
          placeholder={`Buscar por ${SEARCH_FIELDS.find((f) => f.value === searchField)?.label.toLowerCase()}`}
          style={{ flex: 1, minWidth: "240px", background: "#18181b", color: "#fff", border: "1px solid #3f3f46", borderRadius: "8px", padding: "10px 12px" }}
        />

        <button type="button" onClick={applyFilters} style={{ padding: "10px 14px", borderRadius: "8px", border: "1px solid #22c55e", background: "#22c55e", color: "#09090b", cursor: "pointer", fontWeight: 700 }}>
          Buscar
        </button>
        <button type="button" onClick={clearSearch} style={{ padding: "10px 14px", borderRadius: "8px", border: "1px solid #3f3f46", background: "#18181b", color: "#fff", cursor: "pointer", fontWeight: 600 }}>
          Limpiar
        </button>
        <button
          type="button"
          onClick={handleExport}
          disabled={exportLoading}
          style={{ padding: "10px 14px", borderRadius: "8px", border: "1px solid #3f3f46", background: "#18181b", color: exportLoading ? "#52525b" : "#fff", cursor: exportLoading ? "not-allowed" : "pointer", fontWeight: 600, display: "flex", alignItems: "center", gap: "6px" }}
        >
          <FiDownload /> {exportLoading ? "Exportando..." : "Exportar CSV"}
        </button>
      </div>

      {initialLoading && <p style={{ color: "#a1a1aa" }}>Cargando logs...</p>}
      {error && <p style={{ color: "#ef4444" }}>{error}</p>}

      <DataTable titulo="Log Explorer" columns={columnsTable} data={dataTable} />

      <div ref={sentinelRef} style={{ height: "1px" }} />
      {loadingMore && <p style={{ color: "#a1a1aa", marginTop: "12px" }}>Cargando más logs...</p>}
      {!hasMore && dataTable.length > 0 && (
        <p style={{ color: "#71717a", marginTop: "12px" }}>No hay más logs para cargar.</p>
      )}

      <LogDetailModal log={inspectLog} onClose={() => setInspectLog(null)} />
    </>
  );
}
