import React from "react";
import "./FilterBar.css";
import {
  FiSearch,
  FiCalendar,
  FiUser,
  FiZap,
  FiFileText,
  FiSliders,
  FiSettings,
} from "react-icons/fi";

function FilterButton({ icon: Icon, children, wide = false, compact = false, onClick }) {
  return (
    <button
      className={`filter-btn ${wide ? "filter-btn--wide" : ""} ${
        compact ? "filter-btn--compact" : ""
      }`}
      onClick={onClick}
      type="button"
    >
      {Icon && <Icon className="filter-btn__icon" />}
      <span>{children}</span>
    </button>
  );
}

function SearchFilter({ placeholder = "Buscar..." }) {
  return (
    <div className="filter-search">
      <FiSearch className="filter-search__icon" />
      <input type="text" placeholder={placeholder} />
    </div>
  );
}

export default function FilterBar() {
  return (
    <div className="filter-bar">
      <div className="filter-bar__row">
        <SearchFilter />

        <FilterButton icon={FiCalendar}>Rango de tiempo</FilterButton>
        <FilterButton icon={FiUser}>Actor</FilterButton>
        <FilterButton icon={FiZap}>Acción</FilterButton>
        <FilterButton icon={FiFileText}>Recurso</FilterButton>
        <FilterButton icon={FiSliders} wide>
            0&nbsp;&nbsp;&nbsp;-&nbsp;&nbsp;&nbsp;100
        </FilterButton>

        <button className="filter-advanced-btn" type="button">
            <FiSettings className="filter-advanced-btn__icon" />
            <span>Filtros Avanzados</span>
        </button>
     </div>

      <div className="filter-bar__bottom">
        <FilterButton compact>Últimas 24h</FilterButton>
        <FilterButton compact>Últimos 7d</FilterButton>
        <FilterButton compact>Personalizado</FilterButton>
      </div>
    </div>
  );
}
