export default function RainfallControls({ rainfall, setRainfall, yamunaLevel, setYamunaLevel }) {
  const presets = [50, 100, 150];

  return (
    <section className="panel">
      <h3>Rainfall Scenario</h3>
      <div className="button-row">
        {presets.map((mm) => (
          <button
            key={mm}
            className={rainfall === mm ? "active" : ""}
            onClick={() => setRainfall(mm)}
          >
            {mm} mm/hr
          </button>
        ))}
      </div>

      <label>
        Custom Rainfall: <strong>{rainfall} mm/hr</strong>
      </label>
      <input
        type="range"
        min="0"
        max="250"
        step="5"
        value={rainfall}
        onChange={(e) => setRainfall(Number(e.target.value))}
      />

      <label>
        Yamuna Level: <strong>{yamunaLevel.toFixed(1)} m</strong>
      </label>
      <input
        type="range"
        min="195"
        max="210"
        step="0.1"
        value={yamunaLevel}
        onChange={(e) => setYamunaLevel(Number(e.target.value))}
      />
    </section>
  );
}
