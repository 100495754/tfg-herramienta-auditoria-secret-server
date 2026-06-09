import React from "react";
import "./RulesToolBar.css";
import SSButton from "../common/SSButton";
import {
  FiSearch,
  FiFilter,
} from "react-icons/fi";

function ToolbarTabButton({ label, active = false, danger = false, onClick }) {
  return (
    <button
      type="button"
      onClick={onClick}
      className={`rules-toolbar__tab-btn ${active ? "is-active" : ""} ${danger ? "is-danger" : ""}`}
    >
      {label}
    </button>
  );
}

export default function RulesToolbar({
  searchValue,
  onSearchChange,
  activeStatus = "all",
  onStatusChange,
  severityValue = "all",
  onSeverityChange,
  selectedCount = 0,
  onEnable,
  onDisable,
  onDelete,
  onCreateRule,
}) {
  return (
    <div className="rules-toolbar">
      <div className="rules-toolbar__top">
        <div className="rules-toolbar__search">
          <FiSearch className="rules-toolbar__search-icon" />
          <input
            type="text"
            value={searchValue}
            onChange={onSearchChange}
            placeholder="Buscar por nombre o condición..."
          />
        </div>

        <div className="rules-toolbar__tabs">
          <ToolbarTabButton
            label="All"
            active={activeStatus === "all"}
            onClick={() => onStatusChange?.("all")}
          />
          <ToolbarTabButton
            label="Active"
            active={activeStatus === "active"}
            onClick={() => onStatusChange?.("active")}
          />
          <ToolbarTabButton
            label="Disabled"
            active={activeStatus === "disabled"}
            onClick={() => onStatusChange?.("disabled")}
          />
          <ToolbarTabButton
            label="High Risk"
            active={activeStatus === "high-risk"}
            danger
            onClick={() => onStatusChange?.("high-risk")}
          />
        </div>
      </div>

      <div className="rules-toolbar__bottom">
        <div className="rules-toolbar__filters-group">
          <button type="button" className="rules-toolbar__filter-icon-btn" aria-label="Filtros">
            <FiFilter />
          </button>

          <select
            className="rules-toolbar__select-btn"
            value={severityValue}
            onChange={(e) => onSeverityChange?.(e.target.value)}
          >
            <option value="all">Todas</option>
            <option value="critical">Crítica</option>
            <option value="high">Alta</option>
            <option value="medium">Media</option>
            <option value="low">Baja</option>
          </select>
        </div>

        <div className="rules-toolbar__actions-group">
          <span className="rules-toolbar__selected-count">
            {selectedCount} seleccionados
          </span>

          <SSButton onClick={onCreateRule}>Crear regla</SSButton>
          <SSButton onClick={onEnable}>Enable</SSButton>
          <SSButton variant="outline" onClick={onDisable}>Disable</SSButton>
          <SSButton variant="danger" onClick={onDelete}>Delete</SSButton>
        </div>
      </div>
    </div>
  );
}