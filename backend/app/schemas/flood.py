from typing import Any

from pydantic import BaseModel


class SimulationRequest(BaseModel):
    rainfall: float


class SimulationSummary(BaseModel):
    rainfall: float
    total_cells: int
    total_hotspots: int
    average_risk: float
    average_water_depth_m: float


class SimulationCellFeature(BaseModel):
    id: int
    ward_id: int
    ward_name: str
    risk_score: float
    water_depth_m: float
    runoff_m3: float
    drain_capacity_m3: float
    category: str
    centroid: list[float]
    geometry_geojson: dict[str, Any]


class SimulationResponse(BaseModel):
    summary: SimulationSummary
    cells: list[SimulationCellFeature]


class WardReadiness(BaseModel):
    ward_id: int
    ward_name: str
    average_risk: float
    readiness_score: float
    total_hotspots: int
    action_level: str


class GridCellDetail(BaseModel):
    id: int
    ward_id: int
    ward_name: str
    elevation_m: float
    runoff_coefficient: float
    drain_capacity_m3: float
    river_proximity_m: float
    risk_score: float
    water_depth_m: float
    geometry_geojson: dict[str, Any]


class PredictiveSummary(BaseModel):
    lead_hours: int
    area_query: str | None = None
    projected_rainfall_mm: float
    historical_avg_rainfall_mm: float
    projected_yamuna_level_m: float
    overflow_likelihood: float
    drainage_efficiency: float
    total_cells: int
    target_hotspots: int
    detected_hotspots: int
    hotspot_threshold_used: float
    city_average_risk: float
    city_average_water_depth_m: float
    matched_wards: list[str] = []


class PredictiveHotspotFeature(BaseModel):
    id: int
    ward_id: int
    ward_name: str
    risk_score: float
    water_depth_m: float
    runoff_m3: float
    adjusted_drain_capacity_m3: float
    category: str
    centroid: list[float]
    extrusion_height_m: float
    geometry_geojson: dict[str, Any]


class WardPreMonsoonReadiness(BaseModel):
    ward_id: int
    ward_name: str
    average_risk: float
    readiness_score: float
    total_hotspots: int
    hotspot_density: float
    projected_avg_water_depth_m: float
    action_level: str
    pumps_recommended: int
    response_crews_recommended: int
    priority_rank: int = 0


class PredictiveEngineResponse(BaseModel):
    summary: PredictiveSummary
    hotspots: list[PredictiveHotspotFeature]
    ward_readiness: list[WardPreMonsoonReadiness]
