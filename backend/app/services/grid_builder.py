from __future__ import annotations

import geopandas as gpd
import numpy as np
from shapely.geometry import box


def build_grid_wgs84(
    min_lon: float,
    min_lat: float,
    max_lon: float,
    max_lat: float,
    cell_size_m: int = 50,
    max_cells: int = 45000,
) -> gpd.GeoDataFrame:
    """Generate a regular meter-based grid and return polygons in EPSG:4326."""
    boundary = gpd.GeoDataFrame(geometry=[box(min_lon, min_lat, max_lon, max_lat)], crs=4326)
    projected = boundary.to_crs(32643)
    xmin, ymin, xmax, ymax = projected.total_bounds

    xs = np.arange(xmin, xmax, cell_size_m)
    ys = np.arange(ymin, ymax, cell_size_m)

    cells = []
    for y in ys:
        for x in xs:
            cells.append(box(x, y, x + cell_size_m, y + cell_size_m))
            if len(cells) >= max_cells:
                break
        if len(cells) >= max_cells:
            break

    grid = gpd.GeoDataFrame({"geometry": cells}, crs=32643)
    return grid.to_crs(4326)
