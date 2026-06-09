import React, { useEffect, useMemo, useState } from "react";
import SSButton from "../common/SSButton";
import "./CreateRuleSlide.css";

const SEVERITY_OPTIONS = [
  { label: "Crítica", value: "critical", riskScore: 0.9 },
  { label: "Alta", value: "high", riskScore: 0.7 },
  { label: "Media", value: "medium", riskScore: 0.4 },
  { label: "Baja", value: "low", riskScore: 0.2 },
];

const OPERATOR_OPTIONS = [
  { label: "==", value: "==" },
  { label: "!=", value: "!=" },
  { label: ">", value: ">" },
  { label: "<", value: "<" },
  { label: ">=", value: ">=" },
  { label: "<=", value: "<=" },
  { label: "in", value: "in" },
  { label: "not_in", value: "not_in" },
  { label: "contains_any", value: "contains_any" },
];

const FIELD_SUGGESTIONS = [
  "actor.ip",
  "actor.user.name",
  "actor.user.id",
  "event.action",
  "event.category",
  "event.code",
  "event.severity",
  "resource.name",
  "resource.type",
];

function parseTargetValueByOperator(operator, rawValue) {
  const trimmed = rawValue.trim();

  if (operator === "in" || operator === "not_in" || operator === "contains_any") {
    return trimmed
      .split(",")
      .map((item) => item.trim())
      .filter(Boolean);
  }

  if (trimmed === "true") return true;
  if (trimmed === "false") return false;

  if (trimmed !== "" && !Number.isNaN(Number(trimmed))) {
    return Number(trimmed);
  }

  return trimmed;
}

function getTargetPlaceholder(operator) {
  if (operator === "in" || operator === "not_in" || operator === "contains_any") {
    return "valor1, valor2, valor3";
  }

  return "Introduce un valor";
}

export default function CreateRuleSlide({
  isOpen,
  onClose,
  onCreate,
  loading = false,
}) {
  const [name, setName] = useState("");
  const [severity, setSeverity] = useState("medium");
  const [enabled, setEnabled] = useState(true);
  const [fieldToCheck, setFieldToCheck] = useState("actor.ip");
  const [operator, setOperator] = useState("==");
  const [targetValueRaw, setTargetValueRaw] = useState("");
  const [errors, setErrors] = useState({});

  useEffect(() => {
    if (!isOpen) {
      setName("");
      setSeverity("medium");
      setEnabled(true);
      setFieldToCheck("actor.ip");
      setOperator("==");
      setTargetValueRaw("");
      setErrors({});
    }
  }, [isOpen]);

  const selectedSeverity = useMemo(() => {
    return SEVERITY_OPTIONS.find((item) => item.value === severity) ?? SEVERITY_OPTIONS[2];
  }, [severity]);

  function validate() {
    const nextErrors = {};

    if (!name.trim()) {
      nextErrors.name = "El nombre de la regla es obligatorio.";
    }

    if (!fieldToCheck.trim()) {
      nextErrors.fieldToCheck = "Debes indicar el campo a evaluar.";
    }

    if (!operator) {
      nextErrors.operator = "Debes seleccionar un operador.";
    }

    if (!targetValueRaw.trim()) {
      nextErrors.targetValue = "Debes indicar un valor objetivo.";
    }

    setErrors(nextErrors);
    return Object.keys(nextErrors).length === 0;
  }

  async function handleSubmit(event) {
    event.preventDefault();

    if (!validate()) {
      return;
    }

    const payload = {
      name: name.trim(),
      enabled,
      is_active: enabled,
      risk_score: selectedSeverity.riskScore,
      field_to_check: fieldToCheck.trim(),
      operator,
      target_value: parseTargetValueByOperator(operator, targetValueRaw),
    };

    await onCreate(payload);
  }

  if (!isOpen) return null;

  return (
  <>
    <div
      className={`rules-slide-backdrop ${isOpen ? "is-open" : ""}`}
      onClick={onClose}
    />

    <aside
      className={`rules-slide-panel ${isOpen ? "is-open" : ""}`}
      aria-label="Crear nueva regla"
    >
      <div className="rules-slide-panel__header">
        <div>
          <h2>Crear regla</h2>
          <p>Define una nueva regla dinámica para el motor de detección.</p>
        </div>

        <button
          type="button"
          className="rules-slide-panel__close"
          onClick={onClose}
          aria-label="Cerrar"
        >
          ×
        </button>
      </div>

      <form className="rules-slide-form" onSubmit={handleSubmit}>
        <div className="rules-slide-form__group">
          <label htmlFor="rule-name">Nombre de la regla</label>
          <input
            id="rule-name"
            type="text"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Ej. Acceso desde IP sospechosa"
          />
          {errors.name && <span className="rules-slide-form__error">{errors.name}</span>}
        </div>

        <div className="rules-slide-form__row">
          <div className="rules-slide-form__group">
            <label htmlFor="rule-severity">Severidad</label>
            <select
              id="rule-severity"
              value={severity}
              onChange={(e) => setSeverity(e.target.value)}
            >
              {SEVERITY_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
          </div>

          <div className="rules-slide-form__group">
            <label htmlFor="rule-enabled">Enabled</label>
            <select
              id="rule-enabled"
              value={enabled ? "true" : "false"}
              onChange={(e) => setEnabled(e.target.value === "true")}
            >
              <option value="true">true</option>
              <option value="false">false</option>
            </select>
          </div>
        </div>

        <div className="rules-slide-form__section">
          <h3>Condiciones</h3>
          <p>
            Esta versión crea una condición compatible con tu motor actual:
            <code> field_to_check + operator + target_value </code>
          </p>
        </div>

        <div className="rules-slide-form__group">
          <label htmlFor="rule-field">Campo</label>
          <input
            id="rule-field"
            list="rule-field-suggestions"
            type="text"
            value={fieldToCheck}
            onChange={(e) => setFieldToCheck(e.target.value)}
            placeholder="Ej. actor.ip"
          />
          <datalist id="rule-field-suggestions">
            {FIELD_SUGGESTIONS.map((item) => (
              <option key={item} value={item} />
            ))}
          </datalist>
          {errors.fieldToCheck && (
            <span className="rules-slide-form__error">{errors.fieldToCheck}</span>
          )}
        </div>

        <div className="rules-slide-form__row">
          <div className="rules-slide-form__group">
            <label htmlFor="rule-operator">Operador</label>
            <select
              id="rule-operator"
              value={operator}
              onChange={(e) => setOperator(e.target.value)}
            >
              {OPERATOR_OPTIONS.map((option) => (
                <option key={option.value} value={option.value}>
                  {option.label}
                </option>
              ))}
            </select>
            {errors.operator && (
              <span className="rules-slide-form__error">{errors.operator}</span>
            )}
          </div>

          <div className="rules-slide-form__group">
            <label htmlFor="rule-target-value">Valor objetivo</label>
            <input
              id="rule-target-value"
              type="text"
              value={targetValueRaw}
              onChange={(e) => setTargetValueRaw(e.target.value)}
              placeholder={getTargetPlaceholder(operator)}
            />
            {errors.targetValue && (
              <span className="rules-slide-form__error">{errors.targetValue}</span>
            )}
          </div>
        </div>

        <div className="rules-slide-form__hint">
          {["in", "not_in", "contains_any"].includes(operator) ? (
            <span>Para este operador, separa varios valores con comas.</span>
          ) : (
            <span>Se convierten automáticamente booleanos y números cuando aplica.</span>
          )}
        </div>

        <div className="rules-slide-form__footer">
          <SSButton type="button" onClick={onClose} disabled={loading}>
            Cancelar
          </SSButton>

          <SSButton type="submit" disabled={loading}>
            {loading ? "Creando..." : "Crear"}
          </SSButton>
        </div>
      </form>
    </aside>
  </>
);
}