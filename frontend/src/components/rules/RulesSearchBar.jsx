import React from "react";
import "./RulesSearchBar.css";
import { FiSearch } from "react-icons/fi";

export default function RulesSearchBar({
  value,
  onChange,
  placeholder = "Buscar por nombre o condición...",
}) {
  return (
    <div className="rules-searchbar">
      <FiSearch className="rules-searchbar__icon" />
      <input
        type="text"
        value={value}
        onChange={onChange}
        placeholder={placeholder}
        className="rules-searchbar__input"
      />
    </div>
  );
}