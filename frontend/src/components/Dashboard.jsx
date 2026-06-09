import MainBlock from "../components/home/MainBlock";
import ChartsSeccion from '../components/home/MainCharts';
import DataTable from '../components/common/DataTable';
import { FiEye, FiClock, FiUser, FiBox, FiActivity } from "react-icons/fi";

function buildComparativa(percentage, direction) {
  const sign = direction === "up" ? "+" : "-";
  return `${sign}${percentage}% vs last week`;
}

function formatValue(value) {
  if (!Number.isInteger(value)) return value.toFixed(2);
  return value.toLocaleString("es-ES");
}

const columnsTable = [
  { header: 'TIMESTAMP', render: (row) => <span style={{display:'flex', gap:'8px', alignItems:'center', color: '#a1a1aa'}}><FiClock/> {row.time}</span> },
  { header: 'ACTOR',     render: (row) => <span style={{display:'flex', gap:'8px', alignItems:'center', color: '#e4e4e7'}}><FiUser/> {row.actor}</span> },
  { header: 'ACTION',    render: (row) => <span style={{display:'flex', gap:'8px', alignItems:'center', color: '#e4e4e7'}}><FiActivity/> {row.action}</span> },
  { header: 'RESOURCE',  render: (row) => <span style={{display:'flex', gap:'8px', alignItems:'center', color: '#e4e4e7'}}><FiBox/> {row.resource}</span> },
  { header: 'RISK SCORE',render: (row) => <span className={`badge ${row.risk.toLowerCase()}`}>{row.risk}</span> },
  { header: 'DETAILS',   render: () => <button className="btn-details"><FiEye /> View Details</button> },
];

function Dashboard({ loading, error, metrics, chartsData, recentLogs }) {
  if (loading) {
    return <p style={{ color: "white", padding: "20px" }}>Cargando datos del SOC...</p>;
  }

  if (error) {
    return <p style={{ color: "#ef4444", padding: "20px" }}>Error de conexión: {error}</p>;
  }

  return (
    <>
      <div className="main-info">
        {metrics && (
          <>
            <MainBlock
              titulo="Total Secret Accesses"
              contenido={formatValue(metrics.total_secret_accesses.value)}
              comparativa={buildComparativa(metrics.total_secret_accesses.trend_percentage, metrics.total_secret_accesses.trend_direction)}
            />
            <MainBlock
              titulo="Anomalías detectadas"
              contenido={formatValue(metrics.anomalies_detected.value)}
              comparativa={buildComparativa(metrics.anomalies_detected.trend_percentage, metrics.anomalies_detected.trend_direction)}
            />
            <MainBlock
              titulo="Accesos fuera de hora"
              contenido={formatValue(metrics.out_of_hours_accesses.value)}
              comparativa={buildComparativa(metrics.out_of_hours_accesses.trend_percentage, metrics.out_of_hours_accesses.trend_direction)}
            />
            <MainBlock
              titulo="Average Risk Score"
              contenido={formatValue(metrics.average_risk_score.value)}
              comparativa={buildComparativa(metrics.average_risk_score.trend_percentage, metrics.average_risk_score.trend_direction)}
            />
          </>
        )}
      </div>

      <ChartsSeccion trendData={chartsData?.trend} categoryData={chartsData?.category} />

      <DataTable
        titulo="Recent High-Risk Activity"
        columns={columnsTable}
        data={recentLogs}
      />

    </>
  );
}

export default Dashboard;
