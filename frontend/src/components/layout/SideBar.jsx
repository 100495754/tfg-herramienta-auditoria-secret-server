import "./SideBar.css";
import { MdSpaceDashboard, MdOutlineSettings, MdRule } from "react-icons/md";
import { FiAlertCircle, FiCpu } from "react-icons/fi";
import { TbLogs } from "react-icons/tb";
import logoCandado from "../../assets/icon-removebg-preview.png";

// Componente para cada botón del menú lateral
function SideButton({ icon, titulo, activo, onClick }) {
  const Icon = icon;

  return (
    <button className={`card ${activo ? "activo" : ""}`} onClick={onClick}>
      <Icon className="icon" />
      <p className="titulo">{titulo}</p>
    </button>
  );
}

export default function SideBar({ activeTab, onTabChange }) {
  return (
    <div
      style={{
        padding: "20px",
        maxWidth: "250px",
      }}
    >
      <nav className="sidebar-nav">
        <span className="titulo-con-icono">
          <img
            src={logoCandado}
            alt="Logo Secret Server"
            className="icono-candado-img"
          />
          <h2>SS Audit</h2>
        </span>

        <SideButton
          titulo="Dashboard"
          icon={MdSpaceDashboard}
          activo={activeTab === "dashboard"}
          onClick={() => onTabChange("dashboard")}
        />

        <SideButton
          titulo="Rules"
          icon={MdRule}
          activo={activeTab === "rules"}
          onClick={() => onTabChange("rules")}
        />

        <SideButton
          titulo="Anomalies & Alerts"
          icon={FiAlertCircle}
          activo={activeTab === "anomalies"}
          onClick={() => onTabChange("anomalies")}
        />

        <SideButton
          titulo="Log Explorer"
          icon={TbLogs}
          activo={activeTab === "logs"}
          onClick={() => onTabChange("logs")}
        />

        <SideButton
          titulo="Models & Hardware"
          icon={FiCpu}
          activo={activeTab === "models"}
          onClick={() => onTabChange("models")}
        />

        <SideButton
          titulo="Settings"
          icon={MdOutlineSettings}
          activo={activeTab === "settings"}
          onClick={() => onTabChange("settings")}
        />
      </nav>
    </div>
  );
}