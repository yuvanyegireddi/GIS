import { Bar } from "react-chartjs-2";
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  BarElement,
  Tooltip,
  Legend,
} from "chart.js";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Legend);

export default function WardRiskChart({ wards }) {
  const top = wards.slice(0, 10);
  const data = {
    labels: top.map((w) => w.ward_name),
    datasets: [
      {
        label: "Average Flood Risk",
        data: top.map((w) => w.average_risk),
        backgroundColor: "rgba(196, 72, 52, 0.85)",
      },
    ],
  };

  const options = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: { legend: { display: false } },
    scales: { y: { beginAtZero: true, max: 100 } },
  };

  return (
    <section className="panel chart-panel">
      <h3>Top 10 High-Risk Wards</h3>
      <div className="chart-wrap">
        <Bar data={data} options={options} />
      </div>
    </section>
  );
}
