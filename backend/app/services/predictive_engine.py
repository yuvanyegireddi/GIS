from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas import (
    PredictiveEngineResponse,
    PredictiveHotspotFeature,
    PredictiveSummary,
    WardPreMonsoonReadiness,
)
from app.services.live_data import fetch_live_forecast, haversine_distance_km, resolve_area

settings = get_settings()


@dataclass
class PredictiveCell:
    cell_id: int
    ward_id: int
    ward_name: str
    risk_score: float
    water_depth_m: float
    runoff_m3: float
    drain_capacity_m3: float
    category: str
    geom_json: dict
    centroid: list[float]


def _normalize(value: float, min_v: float, max_v: float) -> float:
    if max_v == min_v:
        return 0.0
    return max(0.0, min(1.0, (value - min_v) / (max_v - min_v)))


def _category(risk_score: float) -> str:
    if risk_score >= 80:
        return "high"
    if risk_score >= 55:
        return "medium"
    return "low"


def _action_level(readiness_score: float) -> str:
    if readiness_score >= 75:
        return "Maintain"
    if readiness_score >= 55:
        return "Targeted Intervention"
    return "Immediate Action"


def _read_json_data(file_name: str) -> list[dict]:
    root = Path(__file__).resolve().parents[3]
    file_path = root / "data" / "mock" / file_name
    if not file_path.exists():
        return []
    return json.loads(file_path.read_text(encoding="utf-8"))


def _forecast_rainfall(lead_hours: int) -> tuple[float, float]:
    rainfall = _read_json_data("rainfall_history.json")
    if not rainfall:
        return settings.default_rainfall_mm, 0.0

    rainfall_mm = sorted(max(0.0, float(x.get("rainfall_mm", 0.0))) for x in rainfall)
    n = len(rainfall_mm)
    p80 = rainfall_mm[min(n - 1, max(0, int(0.8 * n) - 1))]
    p95 = rainfall_mm[min(n - 1, max(0, int(0.95 * n) - 1))]
    mean = sum(rainfall_mm) / n

    lead_factor = 1.0 + min(0.25, lead_hours / 480.0)
    forecast_mm = (0.45 * p80 + 0.35 * p95 + 0.2 * mean) * lead_factor
    return round(forecast_mm, 2), round(mean, 2)


def _overflow_likelihood(yamuna_level_m: float | None) -> tuple[float, float]:
    river_levels = _read_json_data("river_levels.json")
    if yamuna_level_m is None and not river_levels:
        return settings.yamuna_level_m, 0.0

    observed_levels = [float(x.get("level_m", 0.0)) for x in river_levels]
    overflow_thresholds = [float(x.get("overflow_threshold_m", settings.yamuna_overflow_threshold_m)) for x in river_levels]
    threshold = overflow_thresholds[0] if overflow_thresholds else settings.yamuna_overflow_threshold_m
    level = yamuna_level_m if yamuna_level_m is not None else (max(observed_levels) if observed_levels else settings.yamuna_level_m)

    if not observed_levels:
        return level, 1.0 if level >= threshold else 0.0

    overflow_hits = sum(1 for x in observed_levels if x >= threshold)
    baseline_prob = overflow_hits / len(observed_levels)
    level_boost = _normalize(level, threshold - 0.5, threshold + 1.0)
    likelihood = min(1.0, 0.65 * baseline_prob + 0.35 * level_boost)
    return level, round(likelihood, 4)


def _drainage_efficiency() -> float:
    drainage_assets = _read_json_data("drainage_assets.json")
    if not drainage_assets:
        return 1.0

    total_capacity = sum(max(0.0, float(x.get("capacity_m3", 0.0))) for x in drainage_assets)
    if total_capacity == 0:
        return 0.85

    active_capacity = sum(
        max(0.0, float(x.get("capacity_m3", 0.0)))
        for x in drainage_assets
        if str(x.get("status", "")).lower() == "active"
    )
    # Keep a floor for resilience assumptions when data coverage is sparse.
    return max(0.65, min(1.0, active_capacity / total_capacity))


def _fetch_cells(db: Session) -> list[dict]:
    query = text(
        """
        SELECT
            gc.id,
            gc.ward_id,
            w.name AS ward_name,
            gc.elevation_m,
            gc.slope_pct,
            gc.flow_direction_deg,
            gc.runoff_coefficient,
            gc.drain_capacity_m3,
            gc.river_proximity_m,
            gc.historical_flood_weight,
            gc.area_m2,
            ST_AsGeoJSON(gc.geom)::json AS geom_json,
            ARRAY[ST_X(ST_Centroid(gc.geom)), ST_Y(ST_Centroid(gc.geom))] AS centroid
        FROM grid_cells gc
        JOIN wards w ON gc.ward_id = w.id
        """
    )
    rows = [dict(row._mapping) for row in db.execute(query).fetchall()]
    for row in rows:
        if isinstance(row["geom_json"], str):
            row["geom_json"] = json.loads(row["geom_json"])
    return rows


def list_available_areas(db: Session) -> list[str]:
    query = text("SELECT name FROM wards ORDER BY name")
    return [str(row[0]) for row in db.execute(query).fetchall()]


def _filter_rows(
    rows: list[dict],
    area_query: str | None,
    latitude: float | None = None,
    longitude: float | None = None,
    radius_km: float = 3.0,
) -> tuple[list[dict], list[str]]:
    if latitude is not None and longitude is not None:
        filtered = [
            row
            for row in rows
            if haversine_distance_km(latitude, longitude, row["centroid"][1], row["centroid"][0]) <= radius_km
        ]
        matched = sorted({str(row["ward_name"]) for row in filtered})
        return filtered, matched

    if not area_query:
        matched = sorted({str(row["ward_name"]) for row in rows})
        return rows, matched

    term = area_query.strip().lower()
    filtered = [row for row in rows if term in str(row["ward_name"]).lower()]
    matched = sorted({str(row["ward_name"]) for row in filtered})
    return filtered, matched


def _predict_cell(
    row: dict,
    forecast_rainfall_mm: float,
    drainage_efficiency: float,
    overflow_likelihood: float,
    antecedent_wetness: float = 0.25,
) -> PredictiveCell:
    area_m2 = float(row["area_m2"])
    wetness_boost = 1.0 + min(0.35, antecedent_wetness * 0.6)
    effective_drain = max(1.0, float(row["drain_capacity_m3"]) * drainage_efficiency / wetness_boost)
    runoff_m3 = (forecast_rainfall_mm / 1000.0) * float(row["runoff_coefficient"]) * area_m2 * wetness_boost
    water_depth_m = max(0.0, (runoff_m3 - effective_drain) / area_m2)

    elevation_risk = 1.0 - _normalize(float(row["elevation_m"]), 180.0, 245.0)
    slope_pooling_risk = 1.0 - _normalize(float(row["slope_pct"]), 0.05, 8.0)
    drain_deficiency = _normalize(runoff_m3 - effective_drain, -20.0, 260.0)
    river_risk = 1.0 - _normalize(float(row["river_proximity_m"]), 100.0, 7000.0)
    historical_weight = float(row["historical_flood_weight"])

    overflow_risk = min(1.0, river_risk + overflow_likelihood * 0.4)
    risk_score = 100.0 * (
        0.25 * elevation_risk
        + 0.25 * drain_deficiency
        + 0.15 * slope_pooling_risk
        + 0.20 * overflow_risk
        + 0.15 * historical_weight
    )
    risk_score = round(max(0.0, min(100.0, risk_score)), 2)

    return PredictiveCell(
        cell_id=int(row["id"]),
        ward_id=int(row["ward_id"]),
        ward_name=str(row["ward_name"]),
        risk_score=risk_score,
        water_depth_m=round(water_depth_m, 4),
        runoff_m3=round(runoff_m3, 3),
        drain_capacity_m3=round(effective_drain, 3),
        category=_category(risk_score),
        geom_json=row["geom_json"],
        centroid=[float(row["centroid"][0]), float(row["centroid"][1])],
    )


def _dynamic_hotspot_threshold(scores: list[float], base_threshold: float, target_hotspots: int) -> float:
    if not scores:
        return base_threshold
    if target_hotspots <= 0:
        return base_threshold

    sorted_scores = sorted(scores, reverse=True)
    idx = min(len(sorted_scores) - 1, target_hotspots - 1)
    target_score = sorted_scores[idx]
    return round(min(base_threshold, target_score), 2)


def run_pre_monsoon_prediction(
    db: Session,
    target_hotspots: int = 2500,
    lead_hours: int = 24,
    yamuna_level_m: float | None = None,
    area_query: str | None = None,
    radius_km: float = 3.0,
) -> PredictiveEngineResponse:
    forecast_rainfall_mm, historical_avg_rainfall_mm = _forecast_rainfall(lead_hours=lead_hours)
    projected_yamuna_level_m, overflow_likelihood = _overflow_likelihood(yamuna_level_m=yamuna_level_m)
    drainage_efficiency = _drainage_efficiency()
    resolved_name = area_query
    resolved_lat = None
    resolved_lon = None
    antecedent_wetness = 0.25

    if area_query:
        try:
            resolved = resolve_area(area_query)
        except Exception:
            resolved = None

        if resolved:
            resolved_name = resolved.name
            resolved_lat = resolved.latitude
            resolved_lon = resolved.longitude
            try:
                live_forecast = fetch_live_forecast(resolved.latitude, resolved.longitude)
                # Blend peak-hour intensity and 24h accumulation to keep the hydrology model stable.
                forecast_rainfall_mm = round(
                    max(
                        live_forecast.peak_hourly_precip_mm,
                        0.55 * live_forecast.peak_hourly_precip_mm + 0.45 * live_forecast.total_precip_24h_mm,
                    ),
                    2,
                )
                historical_avg_rainfall_mm = live_forecast.total_precip_24h_mm
                antecedent_wetness = live_forecast.avg_soil_moisture
            except Exception:
                pass

    rows, matched_wards = _filter_rows(
        _fetch_cells(db),
        area_query=area_query,
        latitude=resolved_lat,
        longitude=resolved_lon,
        radius_km=radius_km,
    )
    predicted = [
        _predict_cell(
            row=row,
            forecast_rainfall_mm=forecast_rainfall_mm,
            drainage_efficiency=drainage_efficiency,
            overflow_likelihood=overflow_likelihood,
            antecedent_wetness=antecedent_wetness,
        )
        for row in rows
    ]

    if not predicted:
        return PredictiveEngineResponse(
            summary=PredictiveSummary(
                lead_hours=lead_hours,
                area_query=resolved_name,
                projected_rainfall_mm=forecast_rainfall_mm,
                historical_avg_rainfall_mm=historical_avg_rainfall_mm,
                projected_yamuna_level_m=round(projected_yamuna_level_m, 2),
                overflow_likelihood=overflow_likelihood,
                drainage_efficiency=round(drainage_efficiency, 4),
                total_cells=0,
                target_hotspots=target_hotspots,
                detected_hotspots=0,
                hotspot_threshold_used=settings.hotspot_threshold,
                city_average_risk=0.0,
                city_average_water_depth_m=0.0,
                matched_wards=[],
            ),
            hotspots=[],
            ward_readiness=[],
        )

    dynamic_threshold = _dynamic_hotspot_threshold(
        scores=[x.risk_score for x in predicted],
        base_threshold=settings.hotspot_threshold,
        target_hotspots=target_hotspots,
    )
    hotspots = [x for x in predicted if x.risk_score >= dynamic_threshold]
    hotspots.sort(key=lambda x: x.risk_score, reverse=True)

    hotspot_features = [
        PredictiveHotspotFeature(
            id=x.cell_id,
            ward_id=x.ward_id,
            ward_name=x.ward_name,
            risk_score=x.risk_score,
            water_depth_m=x.water_depth_m,
            runoff_m3=x.runoff_m3,
            adjusted_drain_capacity_m3=x.drain_capacity_m3,
            category=x.category,
            centroid=x.centroid,
            extrusion_height_m=round(max(0.3, x.water_depth_m * 18.0), 3),
            geometry_geojson=x.geom_json,
        )
        for x in hotspots
    ]

    wards: dict[int, list[PredictiveCell]] = {}
    for cell in predicted:
        wards.setdefault(cell.ward_id, []).append(cell)

    ward_response: list[WardPreMonsoonReadiness] = []
    for ward_id, cells in wards.items():
        avg_risk = sum(x.risk_score for x in cells) / len(cells)
        avg_depth = sum(x.water_depth_m for x in cells) / len(cells)
        ward_hotspots = sum(1 for x in cells if x.risk_score >= dynamic_threshold)
        hotspot_density = ward_hotspots / len(cells)
        ward_risk_index = min(100.0, 0.7 * avg_risk + 20.0 * hotspot_density + 10.0 * min(1.0, avg_depth / 0.25))
        readiness = round(100.0 - ward_risk_index, 2)

        pumps_recommended = max(1, int(round((ward_hotspots / 180.0) + (avg_depth * 4.0))))
        crew_recommended = max(2, int(round(4 + hotspot_density * 10)))

        ward_response.append(
            WardPreMonsoonReadiness(
                ward_id=ward_id,
                ward_name=cells[0].ward_name,
                average_risk=round(avg_risk, 2),
                readiness_score=readiness,
                total_hotspots=ward_hotspots,
                hotspot_density=round(hotspot_density, 4),
                projected_avg_water_depth_m=round(avg_depth, 4),
                action_level=_action_level(readiness),
                pumps_recommended=pumps_recommended,
                response_crews_recommended=crew_recommended,
            )
        )

    ward_response.sort(key=lambda x: x.readiness_score)
    for idx, ward in enumerate(ward_response, start=1):
        ward.priority_rank = idx

    avg_risk_city = round(sum(x.risk_score for x in predicted) / max(1, len(predicted)), 2)
    avg_depth_city = round(sum(x.water_depth_m for x in predicted) / max(1, len(predicted)), 4)

    summary = PredictiveSummary(
        lead_hours=lead_hours,
        area_query=resolved_name,
        projected_rainfall_mm=forecast_rainfall_mm,
        historical_avg_rainfall_mm=historical_avg_rainfall_mm,
        projected_yamuna_level_m=round(projected_yamuna_level_m, 2),
        overflow_likelihood=overflow_likelihood,
        drainage_efficiency=round(drainage_efficiency, 4),
        total_cells=len(predicted),
        target_hotspots=target_hotspots,
        detected_hotspots=len(hotspot_features),
        hotspot_threshold_used=dynamic_threshold,
        city_average_risk=avg_risk_city,
        city_average_water_depth_m=avg_depth_city,
        matched_wards=matched_wards,
    )

    return PredictiveEngineResponse(
        summary=summary,
        hotspots=hotspot_features,
        ward_readiness=ward_response,
    )
