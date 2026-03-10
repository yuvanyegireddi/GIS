from __future__ import annotations

from dataclasses import dataclass
import json
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.schemas import GridCellDetail, SimulationCellFeature, SimulationResponse, SimulationSummary, WardReadiness

settings = get_settings()


@dataclass
class CellComputation:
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


def _action_level(readiness_score: float) -> str:
    if readiness_score >= 75:
        return "Maintain"
    if readiness_score >= 55:
        return "Targeted Intervention"
    return "Immediate Action"


def _category(risk: float) -> str:
    if risk > 75:
        return "high"
    if risk >= 45:
        return "medium"
    return "low"


def _calculate_metrics(row: dict, rainfall_mm: float, yamuna_level_m: float) -> CellComputation:
    area_m2 = row["area_m2"]
    runoff_m3 = (rainfall_mm / 1000.0) * row["runoff_coefficient"] * area_m2
    water_depth_m = max(0.0, (runoff_m3 - row["drain_capacity_m3"]) / area_m2)

    elevation_risk = 1.0 - _normalize(row["elevation_m"], 180.0, 245.0)
    drain_deficiency = _normalize(runoff_m3 - row["drain_capacity_m3"], -20.0, 250.0)
    river_risk = 1.0 - _normalize(row["river_proximity_m"], 100.0, 7000.0)
    historical_weight = row["historical_flood_weight"]

    overflow_factor = 1.0 if yamuna_level_m >= settings.yamuna_overflow_threshold_m else 0.0

    risk_score = 100.0 * (
        0.30 * elevation_risk
        + 0.35 * drain_deficiency
        + 0.20 * min(1.0, river_risk + 0.25 * overflow_factor)
        + 0.15 * historical_weight
    )

    risk_score = round(max(0.0, min(100.0, risk_score)), 2)
    water_depth_m = round(water_depth_m, 4)

    return CellComputation(
        cell_id=row["id"],
        ward_id=row["ward_id"],
        ward_name=row["ward_name"],
        risk_score=risk_score,
        water_depth_m=water_depth_m,
        runoff_m3=round(runoff_m3, 3),
        drain_capacity_m3=row["drain_capacity_m3"],
        category=_category(risk_score),
        geom_json=row["geom_json"],
        centroid=row["centroid"],
    )


def _fetch_cell_rows(db: Session) -> list[dict]:
    query = text(
        """
        SELECT
            gc.id,
            gc.ward_id,
            w.name AS ward_name,
            gc.elevation_m,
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


def simulate_cells(
    db: Session,
    rainfall_mm: float,
    yamuna_level_m: float | None = None,
    sample_size: int | None = 8000,
) -> SimulationResponse:
    rows = _fetch_cell_rows(db)
    level = yamuna_level_m if yamuna_level_m is not None else settings.yamuna_level_m
    computed = [_calculate_metrics(row, rainfall_mm, level) for row in rows]

    sampled = computed
    if sample_size and sample_size > 0 and len(computed) > sample_size:
        stride = max(1, len(computed) // sample_size)
        sampled = computed[::stride][:sample_size]

    features = [
        SimulationCellFeature(
            id=item.cell_id,
            ward_id=item.ward_id,
            ward_name=item.ward_name,
            risk_score=item.risk_score,
            water_depth_m=item.water_depth_m,
            runoff_m3=item.runoff_m3,
            drain_capacity_m3=item.drain_capacity_m3,
            category=item.category,
            centroid=item.centroid,
            geometry_geojson=item.geom_json,
        )
        for item in sampled
    ]

    hotspots = [x for x in computed if x.risk_score > settings.hotspot_threshold]

    summary = SimulationSummary(
        rainfall=rainfall_mm,
        total_cells=len(computed),
        total_hotspots=len(hotspots),
        average_risk=round(sum(x.risk_score for x in computed) / max(len(computed), 1), 2),
        average_water_depth_m=round(sum(x.water_depth_m for x in computed) / max(len(computed), 1), 4),
    )

    return SimulationResponse(summary=summary, cells=features)


def ward_readiness(db: Session, rainfall_mm: float, yamuna_level_m: float | None = None) -> list[WardReadiness]:
    rows = _fetch_cell_rows(db)
    level = yamuna_level_m if yamuna_level_m is not None else settings.yamuna_level_m
    computed = [_calculate_metrics(row, rainfall_mm, level) for row in rows]

    bucket: dict[int, list[CellComputation]] = {}
    for cell in computed:
        bucket.setdefault(cell.ward_id, []).append(cell)

    response: list[WardReadiness] = []
    for ward_id, cells in bucket.items():
        avg_risk = round(sum(x.risk_score for x in cells) / len(cells), 2)
        readiness = round(100.0 - avg_risk, 2)
        response.append(
            WardReadiness(
                ward_id=ward_id,
                ward_name=cells[0].ward_name,
                average_risk=avg_risk,
                readiness_score=readiness,
                total_hotspots=sum(1 for x in cells if x.risk_score > settings.hotspot_threshold),
                action_level=_action_level(readiness),
            )
        )

    response.sort(key=lambda x: x.readiness_score)
    return response


def hotspot_cells(db: Session, rainfall_mm: float, yamuna_level_m: float | None = None) -> list[SimulationCellFeature]:
    results = simulate_cells(db, rainfall_mm, yamuna_level_m=yamuna_level_m)
    return [cell for cell in results.cells if cell.risk_score > settings.hotspot_threshold]


def grid_cell_detail(
    db: Session,
    grid_id: int,
    rainfall_mm: float,
    yamuna_level_m: float | None = None,
) -> GridCellDetail | None:
    rows = _fetch_cell_rows(db)
    target = next((row for row in rows if row["id"] == grid_id), None)
    if not target:
        return None

    level = yamuna_level_m if yamuna_level_m is not None else settings.yamuna_level_m
    c = _calculate_metrics(target, rainfall_mm, level)
    return GridCellDetail(
        id=c.cell_id,
        ward_id=c.ward_id,
        ward_name=c.ward_name,
        elevation_m=target["elevation_m"],
        runoff_coefficient=target["runoff_coefficient"],
        drain_capacity_m3=target["drain_capacity_m3"],
        river_proximity_m=target["river_proximity_m"],
        risk_score=c.risk_score,
        water_depth_m=c.water_depth_m,
        geometry_geojson=c.geom_json,
    )
