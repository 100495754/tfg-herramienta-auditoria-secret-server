import { useState, useEffect } from 'react';
import "../App.css";

import {
  fetchDashboardStats,
  fetchRiskTrend,
  fetchRiskCategory,
  fetchRecentActivity,
  fetchAlerts,
} from './services/api/index.ts';

import { useIdleTimer } from './services/useIdleTimer';
import { useSessionManager } from './services/useSessionManager';

import SideBar from "../components/layout/SideBar";
import Navbar from "../components/layout/Navbar";
import Footer from '../components/layout/Footer';
import AlertsSlide from '../components/layout/AlertsSlide';
import ProfileSlide from '../components/layout/ProfileSlide';
import Anomalies from '../components/Anomalies';
import LogExplorer from '../components/LogExplorer';
import ModelsHardware from '../components/ModelsHardware';
import Rules from '../components/Rules';
import Settings from '../components/Settings';
import Dashboard from './Dashboard';

import { FiClock } from "react-icons/fi";
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend } from "chart.js";
import SSButton from '../components/common/SSButton';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip, Legend);

export function Home() {
  const [activeTab, setActiveTab] = useState("dashboard");

  const [metrics, setMetrics] = useState(null);
  const [recentLogs, setRecentLogs] = useState([]);
  const [chartsData, setChartsData] = useState({ trend: null, category: null });
  const [alerts, setAlerts] = useState([]);
  const [alertCount, setAlertCount] = useState(0);

  const [loadingDashboard, setLoadingDashboard] = useState(true);
  const [errorDashboard, setErrorDashboard] = useState(null);

  useEffect(() => {
    async function loadAllDashboardData() {
      try {
        setLoadingDashboard(true);
        const [statsRes, trendRes, categoryRes, activityRes, alertsRes] = await Promise.all([
          fetchDashboardStats(),
          fetchRiskTrend(),
          fetchRiskCategory(),
          fetchRecentActivity(),
          fetchAlerts("open"),
        ]);

        setMetrics(statsRes.metrics);
        setChartsData({ trend: trendRes, category: categoryRes });
        setRecentLogs(activityRes.logs);
        setAlerts(alertsRes.items || []);
        setAlertCount(alertsRes.total || 0);
      } catch (err) {
        setErrorDashboard(err.message);
      } finally {
        setLoadingDashboard(false);
      }
    }
    loadAllDashboardData();
  }, []);

  const { mostrarPopup, cuentaAtras, manejarInactividad, renovarSesion } = useSessionManager(30);
  useIdleTimer(manejarInactividad, 1800000);

  const [alertsSlideOpen, setAlertsSlideOpen] = useState(false);
  const [profileSlideOpen, setProfileSlideOpen] = useState(false);

  function handleLogout() {
    localStorage.removeItem("token");
    localStorage.removeItem("refresh_token");
    window.location.href = "/login";
  }

  const [isModalOpen, setIsModalOpen] = useState(false);
  const [selectedAlert, setSelectedAlert] = useState(null);

  function handleOpenAlert(alertRow) { setSelectedAlert(alertRow); setIsModalOpen(true); }
  function handleCloseAlert() { setIsModalOpen(false); setSelectedAlert(null); }

  const navbarTitleMap = {
    dashboard: "Inicio", rules: "Rules", anomalies: "Anomalies & Alerts",
    logs: "Log Explorer", models: "Models & Hardware", settings: "Configuración",
  };

  return (
    <>
      <div className="top">
        <aside className="layout-sidebar">
          <SideBar activeTab={activeTab} onTabChange={setActiveTab} />
        </aside>

        <main className="layout-main">
          <Navbar
            titulo={navbarTitleMap[activeTab] || "Inicio"}
            alertCount={alertCount}
            onBellClick={() => setAlertsSlideOpen(true)}
            onAvatarClick={() => setProfileSlideOpen(true)}
          />

          <section className="layout-content">
            {activeTab === "dashboard" && (
              <Dashboard
                loading={loadingDashboard}
                error={errorDashboard}
                metrics={metrics}
                chartsData={chartsData}
                recentLogs={recentLogs}
                alerts={alerts}
                modalState={{
                  isModalOpen,
                  selectedAlert,
                  onOpenAlert: handleOpenAlert,
                  onCloseAlert: handleCloseAlert,
                  onViewDetails: () => setActiveTab("anomalies"),
                }}
              />
            )}
            {activeTab === "rules" && <Rules />}
            {activeTab === "anomalies" && <Anomalies />}
            {activeTab === "logs" && <LogExplorer />}
            {activeTab === "models" && <ModelsHardware />}
            {activeTab === "settings" && <Settings />}
          </section>

          {mostrarPopup && (
            <div className="overlay-inactividad">
              <div className="popup-inactividad">
                <h2>Tu sesión está a punto de caducar</h2>
                <p>Llevas mucho tiempo inactivo. La sesión se cerrará en <strong>{cuentaAtras}</strong> segundos. ¿Sigues ahí?</p>
                <SSButton onClick={renovarSesion} icon={FiClock}>
                  Sí, renovar sesión
                </SSButton>
              </div>
            </div>
          )}

          <AlertsSlide
            isOpen={alertsSlideOpen}
            onClose={() => setAlertsSlideOpen(false)}
            alerts={alerts}
            onNavigate={() => setActiveTab("anomalies")}
          />

          <ProfileSlide
            isOpen={profileSlideOpen}
            onClose={() => setProfileSlideOpen(false)}
            onLogout={handleLogout}
          />
        </main>
      </div>
      <Footer />
    </>
  );
}
