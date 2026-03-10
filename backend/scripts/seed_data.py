from __future__ import annotations

import argparse
import random
from dataclasses import dataclass

from shapely.geometry import Polygon
from sqlalchemy import text

from app.db.init_db import create_all
from app.db.session import SessionLocal
from app.services.grid_builder import build_grid_wgs84


@dataclass
class Bounds:
    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float


def build_wards(bounds: Bounds) -> list[dict]:
    names = [
        "Civil Lines", "Karol Bagh", "Sadar Paharganj", "Rohini",
        "Najafgarh", "Dwarka", "Narela", "Shahdara",
        "Mayur Vihar", "Lajpat Nagar", "Saket", "Chittaranjan Park",
    ]

    cols = 4
    rows = 3
    lon_step = (bounds.max_lon - bounds.min_lon) / cols
    lat_step = (bounds.max_lat - bounds.min_lat) / rows

    wards: list[dict] = []
    idx = 0
    for r in range(rows):
        for c in range(cols):
            x0 = bounds.min_lon + c * lon_step
            y0 = bounds.min_lat + r * lat_step
            x1 = x0 + lon_step
            y1 = y0 + lat_step
            poly = Polygon([(x0, y0), (x1, y0), (x1, y1), (x0, y1), (x0, y0)])
            wards.append(
                {
                    "name": names[idx],
                    "zone": f"Zone-{r+1}",
                    "population": random.randint(110000, 260000),
                    "wkt": poly.wkt,
                    "bbox": (x0, y0, x1, y1),
                }
            )
            idx += 1
    return wards


def ward_id_for_point(lon: float, lat: float, wards: list[dict]) -> int:
    for i, ward in enumerate(wards, start=1):
        x0, y0, x1, y1 = ward["bbox"]
        if x0 <= lon <= x1 and y0 <= lat <= y1:
            return i
    return 1


def generate_cells(bounds: Bounds, wards: list[dict], max_cells: int) -> list[dict]:
    grid = build_grid_wgs84(
        min_lon=bounds.min_lon,
        min_lat=bounds.min_lat,
        max_lon=bounds.max_lon,
        max_lat=bounds.max_lat,
        cell_size_m=50,
        max_cells=max_cells,
    )

    cells: list[dict] = []

    for poly in grid.geometry:
        centroid = poly.centroid
        center_lon, center_lat = centroid.x, centroid.y

        eastness = (center_lon - bounds.min_lon) / (bounds.max_lon - bounds.min_lon)
        northness = (center_lat - bounds.min_lat) / (bounds.max_lat - bounds.min_lat)

        elevation_m = 235 - (40 * eastness) - (12 * (1 - northness)) + random.uniform(-4, 4)
        river_proximity_m = max(40.0, (1 - eastness) * 6500 + random.uniform(-150, 150))
        runoff_coefficient = min(0.95, max(0.35, 0.55 + random.uniform(-0.15, 0.25)))
        drain_capacity = max(8.0, 40 - (28 * eastness) + random.uniform(-6, 8))
        slope_pct = max(0.05, 3.2 - (2.5 * eastness) + random.uniform(-0.3, 0.6))
        flow_direction_deg = (80 + random.uniform(-45, 45)) % 360
        historical_weight = min(1.0, max(0.0, 0.35 + (0.5 * eastness) + random.uniform(-0.2, 0.2)))

        cells.append(
            {
                "ward_id": ward_id_for_point(center_lon, center_lat, wards),
                "elevation_m": round(elevation_m, 2),
                "slope_pct": round(slope_pct, 3),
                "flow_direction_deg": round(flow_direction_deg, 2),
                "runoff_coefficient": round(runoff_coefficient, 3),
                "drain_capacity_m3": round(drain_capacity, 3),
                "rainfall_intensity_mm": 0.0,
                "river_proximity_m": round(river_proximity_m, 2),
                "historical_flood_weight": round(historical_weight, 3),
                "area_m2": 2500.0,
                "wkt": poly.wkt,
            }
        )

    return cells


def seed_database(max_cells: int) -> None:
    create_all()
    db = SessionLocal()

    bounds = Bounds(min_lon=77.14, min_lat=28.56, max_lon=77.24, max_lat=28.66)
    wards = build_wards(bounds)
    cells = generate_cells(bounds, wards, max_cells=max_cells)

    try:
        # Reset sequences so synthetic cell ward_ids continue to match inserted ward IDs.
        db.execute(text("TRUNCATE TABLE grid_cells RESTART IDENTITY CASCADE"))
        db.execute(text("TRUNCATE TABLE wards RESTART IDENTITY CASCADE"))

        for w in wards:
            db.execute(
                text(
                    """
                    INSERT INTO wards (name, zone, population, geom)
                    VALUES (:name, :zone, :population, ST_Multi(ST_GeomFromText(:wkt, 4326)))
                    """
                ),
                w,
            )

        db.execute(
            text(
                """
                INSERT INTO grid_cells (
                    ward_id, elevation_m, slope_pct, flow_direction_deg,
                    runoff_coefficient, drain_capacity_m3, rainfall_intensity_mm,
                    river_proximity_m, historical_flood_weight, area_m2, geom
                ) VALUES (
                    :ward_id, :elevation_m, :slope_pct, :flow_direction_deg,
                    :runoff_coefficient, :drain_capacity_m3, :rainfall_intensity_mm,
                    :river_proximity_m, :historical_flood_weight, :area_m2,
                    ST_GeomFromText(:wkt, 4326)
                )
                """
            ),
            cells,
        )

        db.commit()
        print(f"Seed completed: {len(wards)} wards, {len(cells)} grid cells")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed PostGIS with synthetic Delhi flood grids")
    parser.add_argument("--max-cells", type=int, default=45000)
    args = parser.parse_args()
    seed_database(max_cells=args.max_cells)
