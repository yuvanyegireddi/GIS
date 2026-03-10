import axios from "axios";

const baseURL = import.meta.env.VITE_API_BASE_URL || "/api/v1";

const api = axios.create({
  baseURL,
  timeout: 60000,
});

export async function fetchSimulation(rainfall, yamunaLevel) {
  const { data } = await api.get("/simulate", {
    params: { rainfall, yamuna_level: yamunaLevel },
  });
  return data;
}

export async function fetchWardReadiness(rainfall, yamunaLevel) {
  const { data } = await api.get("/wards/readiness", {
    params: { rainfall, yamuna_level: yamunaLevel },
  });
  return data;
}

export async function fetchHotspots(rainfall, yamunaLevel) {
  const { data } = await api.get("/hotspots", {
    params: { rainfall, yamuna_level: yamunaLevel },
  });
  return data;
}

export async function fetchPreMonsoonPrediction(
  targetHotspots = 2500,
  leadHours = 24,
  yamunaLevel,
  areaQuery,
  radiusKm = 3
) {
  const params = { target_hotspots: targetHotspots, lead_hours: leadHours, radius_km: radiusKm };
  if (typeof yamunaLevel === "number") {
    params.yamuna_level = yamunaLevel;
  }
  if (areaQuery?.trim()) {
    params.area_query = areaQuery.trim();
  }
  const { data } = await api.get("/predictive/pre-monsoon", { params });
  return data;
}

export async function fetchAreas() {
  const { data } = await api.get("/predictive/areas");
  return data;
}
