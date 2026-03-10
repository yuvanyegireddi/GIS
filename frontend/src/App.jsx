import { useEffect, useMemo, useState } from "react";

import { fetchAreas, fetchPreMonsoonPrediction } from "./api/floodApi";
import AreaSearchPanel from "./components/AreaSearchPanel";
import CesiumFloodMap from "./components/CesiumFloodMap";
import KPIBar from "./components/KPIBar";
import ReadinessTable from "./components/ReadinessTable";
import WardRiskChart from "./components/WardRiskChart";

function App() {
  const [areaQuery, setAreaQuery] = useState("Dwarka");
  const [leadHours, setLeadHours] = useState(24);
  const [radiusKm, setRadiusKm] = useState(3);
  const [loading, setLoading] = useState(false);
  const [prediction, setPrediction] = useState(null);
  const [wards, setWards] = useState([]);
  const [hotspots, setHotspots] = useState([]);
  const [areas, setAreas] = useState([]);

  useEffect(() => {
    let active = true;

    async function loadAreas() {
      try {
        const availableAreas = await fetchAreas();
        if (active) {
          setAreas(availableAreas);
        }
      } catch {
        if (active) {
          setAreas([]);
        }
      }
    }

    loadAreas();
    return () => {
      active = false;
    };
  }, []);

  useEffect(() => {
    let active = true;

    async function load() {
      setLoading(true);
      try {
        const result = await fetchPreMonsoonPrediction(2500, leadHours, undefined, areaQuery, radiusKm);

        if (!active) return;

        setPrediction(result);
        setWards(result.ward_readiness || []);
        setHotspots(result.hotspots || []);
      } finally {
        if (active) setLoading(false);
      }
    }

    load();
    return () => {
      active = false;
    };
  }, [areaQuery, leadHours, radiusKm]);

  const title = useMemo(
    () => `Delhi Urban Flood Intelligence System | ${prediction?.summary?.area_query || areaQuery || "Live Search"}`,
    [areaQuery, prediction]
  );

  return (
    <div className="app-shell">
      <header>
        <h1>{title}</h1>
        <p>Live-search predictive 3D GIS for flood hotspots, ward readiness, and proactive deployment planning.</p>
      </header>

      <AreaSearchPanel
        areaQuery={areaQuery}
        setAreaQuery={setAreaQuery}
        leadHours={leadHours}
        setLeadHours={setLeadHours}
        radiusKm={radiusKm}
        setRadiusKm={setRadiusKm}
        areas={areas}
      />

      <KPIBar summary={prediction?.summary} />

      <main className="layout-grid">
        <CesiumFloodMap
          cells={hotspots}
          loading={loading}
          focusLabel={prediction?.summary?.matched_wards?.join(", ") || prediction?.summary?.area_query}
        />
        <div className="stack-col">
          <WardRiskChart wards={wards} />
          <ReadinessTable wards={wards} />
          <section className="panel">
            <h3>Area Prediction Snapshot</h3>
            <p>
              Hotspots detected: <strong>{hotspots.length}</strong>
            </p>
            <p className="small-note">
              Live forecast input is blended with terrain, drainage capacity, and river overflow exposure for the
              searched area.
            </p>
          </section>
        </div>
      </main>
    </div>
  );
}

export default App;
