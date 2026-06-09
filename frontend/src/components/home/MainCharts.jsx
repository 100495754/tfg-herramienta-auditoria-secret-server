import React from "react";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Title,
  Tooltip,
  Legend,
} from "chart.js";
import { Line, Pie } from "react-chartjs-2";
import "./MainCharts.css";

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  ArcElement,
  Title,
  Tooltip,
  Legend
);

export default function ChartsSeccion({ trendData, categoryData }) {
  const lineOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: { display: false },
      title: {
        display: true,
        text: "Risk Score Trend over Time",
        color: "#ffffff",
        font: { size: 16, weight: "bold" },
        align: "start",
        padding: { bottom: 30 },
      },
    },
    scales: {
      x: {
        grid: { display: false },
        ticks: { color: "#a1a1aa" },
      },
      y: {
        min: 0,
        max: 1.0,
        ticks: {
          color: "#a1a1aa",
          stepSize: 0.1,
        },
        grid: {
          color: "#27272a",
          borderDash: [5, 5],
          drawBorder: false,
        },
      },
    },
    elements: {
      point: { radius: 0, hitRadius: 10 },
      line: { tension: 0.4 },
    },
  };

  const pieOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      title: {
        display: true,
        text: "Alerts by Category",
        color: "#ffffff",
        font: { size: 16, weight: "bold" },
        align: "start",
        padding: { bottom: 20 },
      },
      legend: {
        position: "top",
        labels: {
          color: "#e4e4e7",
          usePointStyle: true,
          boxWidth: 8,
          padding: 20,
        },
      },
    },
  };

  const lineData = {
    labels: trendData?.labels ?? [],
    datasets: [
      {
        data: trendData?.data ?? [],
        borderColor: "#3b82f6",
        borderWidth: 2,
        fill: false,
      },
    ],
  };

  const pieData = {
    labels: categoryData?.labels ?? [],
    datasets: [
      {
        data: categoryData?.data ?? [],
        backgroundColor: ["#ef4444", "#facc15", "#22c55e", "#3b82f6", "#a855f7"],
        borderWidth: 0,
      },
    ],
  };

  return (
    <div className="charts-wrapper">
      <div className="chart-card line-chart-container">
        <Line options={lineOptions} data={lineData} />
      </div>

      <div className="chart-card pie-chart-container">
        <Pie options={pieOptions} data={pieData} />
      </div>
    </div>
  );
}