import React, { useEffect, useMemo, useState } from "react";
import "./Rules.css";
import MainBlock from "./home/MainBlock";
import DataTable from "./common/DataTable";
import RulesToolbar from "./rules/RulesToolBar";
import CreateRuleSlide from "./rules/CreateRuleSlide";
import {
  fetchRulesSummary,
  fetchRulesList,
  updateRule,
  deleteRule,
  createRule,
} from "./services/api/index.ts";

function formatTargetValue(targetValue) {
  if (Array.isArray(targetValue)) {
    return targetValue.join(", ");
  }

  if (typeof targetValue === "boolean") {
    return targetValue ? "true" : "false";
  }

  if (targetValue === null || targetValue === undefined) {
    return "-";
  }

  return String(targetValue);
}

function buildCondition(rule) {
  const parts = [];

  if (rule.field_to_check) {
    parts.push(rule.field_to_check);
  }

  if (rule.operator) {
    parts.push(rule.operator);
  }

  if (rule.target_value !== undefined && rule.target_value !== null) {
    parts.push(formatTargetValue(rule.target_value));
  }

  if (rule.threshold !== undefined && rule.threshold !== null) {
    parts.push(`threshold=${rule.threshold}`);
  }

  return parts.length > 0 ? parts.join(" ") : "Sin condición definida";
}

function buildSeverity(riskScore) {
  if (riskScore === null || riskScore === undefined) {
    return "Media";
  }

  if (riskScore >= 0.9) return "Crítica";
  if (riskScore >= 0.7) return "Alta";
  if (riskScore >= 0.4) return "Media";
  return "Baja";
}

function buildSource(rule) {
  if (rule.field_to_check) {
    return rule.field_to_check.toUpperCase();
  }

  if (rule.rule_id) {
    return rule.rule_id.toUpperCase();
  }

  return "RULE ENGINE";
}

function mapRuleFromApi(rule) {
  return {
    id: rule.id,
    name: rule.name,
    source: buildSource(rule),
    severity: buildSeverity(rule.risk_score),
    enabled: rule.enabled ?? rule.is_active ?? false,
    condition: buildCondition(rule),
    lastRun: "N/D",
    hits: rule.hit_count ?? 0,
  };
}

export default function Rules() {
  const [searchTerm, setSearchTerm] = useState("");
  const [activeStatus, setActiveStatus] = useState("all");
  const [severityFilter, setSeverityFilter] = useState("all");

  const [summaryMetrics, setSummaryMetrics] = useState(null);
  const [summaryLoading, setSummaryLoading] = useState(true);
  const [summaryError, setSummaryError] = useState(null);

  const [rulesData, setRulesData] = useState([]);
  const [rulesLoading, setRulesLoading] = useState(true);
  const [rulesError, setRulesError] = useState(null);
  const [bulkUpdating, setBulkUpdating] = useState(false);
  const [creatingRule, setCreatingRule] = useState(false);

  const [selectedRuleIds, setSelectedRuleIds] = useState([]);
  const [isCreateSlideOpen, setIsCreateSlideOpen] = useState(false);

  useEffect(() => {
    let isMounted = true;

    async function loadRulesSummary() {
      try {
        setSummaryLoading(true);
        setSummaryError(null);

        const response = await fetchRulesSummary();

        if (!isMounted) return;
        setSummaryMetrics(response.metrics);
      } catch (error) {
        if (!isMounted) return;
        setSummaryError(error?.message || "Error al cargar métricas");
      } finally {
        setSummaryLoading(false);
      }
    }

    loadRulesSummary();

    return () => {
      isMounted = false;
    };
  }, []);

  useEffect(() => {
    let isMounted = true;

    async function loadRules() {
      try {
        setRulesLoading(true);
        setRulesError(null);

        const response = await fetchRulesList();

        if (!isMounted) return;

        const mappedRules = (response.items ?? []).map(mapRuleFromApi);
        setRulesData(mappedRules);
      } catch (error) {
        if (!isMounted) return;
        setRulesError(error?.message || "Error al cargar reglas");
      } finally {
        setRulesLoading(false);
      }
    }

    loadRules();

    return () => {
      isMounted = false;
    };
  }, []);

  const filteredRules = useMemo(() => {
    let result = [...rulesData];
    const term = searchTerm.trim().toLowerCase();

    if (term) {
      result = result.filter((rule) => {
        return (
          rule.name.toLowerCase().includes(term) ||
          rule.condition.toLowerCase().includes(term) ||
          rule.source.toLowerCase().includes(term) ||
          rule.severity.toLowerCase().includes(term)
        );
      });
    }

    if (activeStatus === "active") {
      result = result.filter((rule) => rule.enabled);
    }

    if (activeStatus === "disabled") {
      result = result.filter((rule) => !rule.enabled);
    }

    if (activeStatus === "high-risk") {
      result = result.filter(
        (rule) =>
          rule.severity.toLowerCase() === "crítica" ||
          rule.severity.toLowerCase() === "alta"
      );
    }

    if (severityFilter !== "all") {
      result = result.filter((rule) => {
        const severity = rule.severity.toLowerCase();

        if (severityFilter === "critical") return severity === "crítica";
        if (severityFilter === "high") return severity === "alta";
        if (severityFilter === "medium") return severity === "media";
        if (severityFilter === "low") return severity === "baja";

        return true;
      });
    }

    return result;
  }, [rulesData, searchTerm, activeStatus, severityFilter]);

  const selectedRules = useMemo(() => {
    return filteredRules.filter((rule) => selectedRuleIds.includes(rule.id));
  }, [filteredRules, selectedRuleIds]);

  function toggleRuleSelection(ruleId) {
    setSelectedRuleIds((prev) => {
      if (prev.includes(ruleId)) {
        return prev.filter((id) => id !== ruleId);
      }
      return [...prev, ruleId];
    });
  }

  async function handleBulkSetEnabled(enabledValue) {
    if (selectedRules.length === 0) {
      return;
    }

    try {
      setBulkUpdating(true);
      setRulesError(null);

      await Promise.all(
        selectedRules.map((rule) => updateRule(rule.id, { enabled: enabledValue }))
      );

      setRulesData((prevRules) =>
        prevRules.map((rule) => {
          const shouldUpdate = selectedRuleIds.includes(rule.id);

          if (!shouldUpdate) return rule;

          return {
            ...rule,
            enabled: enabledValue,
          };
        })
      );

      setSelectedRuleIds([]);
    } catch (error) {
      setRulesError(error?.message || "Error actualizando reglas");
    } finally {
      setBulkUpdating(false);
    }
  }

  async function handleDeleteSelectedRules() {
    if (selectedRules.length === 0) {
      return;
    }

    const confirmed = window.confirm(
      `¿Seguro que quieres eliminar ${selectedRules.length} regla(s)? Esta acción es irreversible.`
    );

    if (!confirmed) {
      return;
    }

    try {
      setBulkUpdating(true);
      setRulesError(null);

      await Promise.all(selectedRules.map((rule) => deleteRule(rule.id)));

      setRulesData((prevRules) =>
        prevRules.filter((rule) => !selectedRuleIds.includes(rule.id))
      );

      setSelectedRuleIds([]);
    } catch (error) {
      setRulesError(error?.message || "Error eliminando reglas");
    } finally {
      setBulkUpdating(false);
    }
  }

  async function handleCreateRule(payload) {
    try {
      setCreatingRule(true);
      setRulesError(null);

      const createdRule = await createRule(payload);
      const mappedRule = mapRuleFromApi(createdRule);

      setRulesData((prev) => [mappedRule, ...prev]);
      setIsCreateSlideOpen(false);
    } catch (error) {
      setRulesError(error?.message || "Error creando la regla");
    } finally {
      setCreatingRule(false);
    }
  }

  const columnsRules = [
    {
      header: "",
      render: (row) => (
        <label className="rule-row-checkbox">
          <input
            type="checkbox"
            checked={selectedRuleIds.includes(row.id)}
            onChange={() => toggleRuleSelection(row.id)}
          />
          <span className="rule-row-checkbox__custom"></span>
        </label>
      ),
      align: "center",
    },
    {
      header: "Nombre de la regla",
      render: (row) => (
        <div className="rule-name-cell">
          <span className="rule-name-cell__title">{row.name}</span>
          <span className="rule-name-cell__source">{row.source}</span>
        </div>
      ),
    },
    {
      header: "Severidad",
      render: (row) => (
        <span className={`rule-badge rule-badge--${row.severity.toLowerCase()}`}>
          {row.severity}
        </span>
      ),
    },
    {
      header: "Estado",
      render: (row) => (
        <label className="rule-switch">
          <input type="checkbox" checked={row.enabled} readOnly />
          <span className="rule-switch__slider"></span>
        </label>
      ),
      align: "center",
    },
    {
      header: "Condición",
      render: (row) => <span className="rule-condition">{row.condition}</span>,
    },
    {
      header: "Última ejecución",
      key: "lastRun",
    },
    {
      header: "Hits",
      key: "hits",
      align: "center",
    },
  ];

  return (
    <section className="rules-page">
      <div className="rules-top-metrics">
        <MainBlock
          titulo="Alertas activadas"
          contenido={summaryLoading ? "..." : summaryMetrics?.alerts_triggered_7d?.value ?? "--"}
        />

        <MainBlock
          titulo="Reglas activas"
          contenido={summaryLoading ? "..." : summaryMetrics?.active_rules?.value ?? "--"}
        />

        <MainBlock
          titulo="Alertas de riesgo crítico activadas"
          contenido={summaryLoading ? "..." : summaryMetrics?.critical_risk_detected?.value ?? "--"}
        />
      </div>

      {summaryError && <div className="rules-summary-error">{summaryError}</div>}
      {rulesError && <div className="rules-summary-error">{rulesError}</div>}

      <div className="rules-table-card">
        <RulesToolbar
          searchValue={searchTerm}
          onSearchChange={(e) => setSearchTerm(e.target.value)}
          activeStatus={activeStatus}
          onStatusChange={setActiveStatus}
          severityValue={severityFilter}
          onSeverityChange={setSeverityFilter}
          severityLabel={
            severityFilter === "all"
              ? "Todas"
              : severityFilter === "critical"
              ? "Crítica"
              : severityFilter === "high"
              ? "Alta"
              : severityFilter === "medium"
              ? "Media"
              : "Baja"
          }
          selectedCount={selectedRules.length}
          onEnable={() => handleBulkSetEnabled(true)}
          onDisable={() => handleBulkSetEnabled(false)}
          onDelete={handleDeleteSelectedRules}
          onCreateRule={() => setIsCreateSlideOpen(true)}
          actionsDisabled={bulkUpdating || rulesLoading || selectedRules.length === 0}
        />

        <DataTable columns={columnsRules} data={rulesLoading ? [] : filteredRules} />
      </div>

      <CreateRuleSlide
        isOpen={isCreateSlideOpen}
        onClose={() => setIsCreateSlideOpen(false)}
        onCreate={handleCreateRule}
        loading={creatingRule}
      />
    </section>
  );
}