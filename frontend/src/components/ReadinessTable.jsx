export default function ReadinessTable({ wards }) {
  return (
    <section className="panel table-panel">
      <h3>Ward Pre-Monsoon Readiness Ranking</h3>
      <div className="table-wrap">
        <table>
          <thead>
            <tr>
              <th>Rank</th>
              <th>Ward</th>
              <th>Readiness</th>
              <th>Avg Risk</th>
              <th>Hotspots</th>
              <th>Pumps</th>
              <th>Action</th>
            </tr>
          </thead>
          <tbody>
            {wards.map((w) => (
              <tr key={w.ward_id}>
                <td>{w.priority_rank}</td>
                <td>{w.ward_name}</td>
                <td>{w.readiness_score}</td>
                <td>{w.average_risk}</td>
                <td>{w.total_hotspots}</td>
                <td>{w.pumps_recommended}</td>
                <td>
                  <span className={`chip ${w.action_level.replace(/\s+/g, "-").toLowerCase()}`}>
                    {w.action_level}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  );
}
