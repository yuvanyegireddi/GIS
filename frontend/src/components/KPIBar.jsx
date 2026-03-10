export default function KPIBar({ summary }) {
  if (!summary) {
    return null;
  }

  const cards = [
    { label: "Total Grid Cells", value: summary.total_cells },
    { label: "Detected Hotspots", value: summary.detected_hotspots },
    { label: "Live Rainfall Signal (mm)", value: summary.projected_rainfall_mm.toFixed(2) },
    { label: "Average Risk", value: summary.city_average_risk.toFixed(2) },
    { label: "Avg Water Depth (m)", value: summary.city_average_water_depth_m.toFixed(3) },
  ];

  return (
    <section className="kpi-grid">
      {cards.map((card) => (
        <article key={card.label} className="kpi-card">
          <p>{card.label}</p>
          <h2>{card.value}</h2>
        </article>
      ))}
    </section>
  );
}
