export default function AreaSearchPanel({
  areaQuery,
  setAreaQuery,
  leadHours,
  setLeadHours,
  radiusKm,
  setRadiusKm,
  areas,
}) {
  return (
    <section className="panel search-panel">
      <h3>Live Area Search</h3>
      <p className="small-note">
        Search a locality or ward. The backend resolves the place from the internet and builds a 3D prediction for the
        surrounding area.
      </p>

      <label htmlFor="area-query">
        Area / locality
      </label>
      <input
        id="area-query"
        className="text-input"
        type="text"
        list="area-suggestions"
        placeholder="Search Dwarka, Saket, Rohini..."
        value={areaQuery}
        onChange={(e) => setAreaQuery(e.target.value)}
      />
      <datalist id="area-suggestions">
        {areas.map((area) => (
          <option key={area} value={area} />
        ))}
      </datalist>

      <label>
        Forecast horizon: <strong>{leadHours} hours</strong>
      </label>
      <input
        type="range"
        min="6"
        max="72"
        step="6"
        value={leadHours}
        onChange={(e) => setLeadHours(Number(e.target.value))}
      />

      <label>
        Search radius: <strong>{radiusKm.toFixed(1)} km</strong>
      </label>
      <input
        type="range"
        min="1"
        max="8"
        step="0.5"
        value={radiusKm}
        onChange={(e) => setRadiusKm(Number(e.target.value))}
      />
    </section>
  );
}
