from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import rasterio


@dataclass
class TerrainDerivatives:
    slope_percent: np.ndarray
    flow_direction_deg: np.ndarray


def derive_slope_and_flow_direction(dem_path: str) -> TerrainDerivatives:
    """Compute slope (%) and D8-like flow direction (degrees) from DEM raster."""
    with rasterio.open(dem_path) as src:
        dem = src.read(1, masked=True).filled(np.nan)
        x_res, y_res = src.res

    grad_y, grad_x = np.gradient(dem, y_res, x_res)

    slope_radians = np.arctan(np.sqrt(grad_x ** 2 + grad_y ** 2))
    slope_percent = np.tan(slope_radians) * 100.0

    flow_direction_rad = np.arctan2(-grad_y, -grad_x)
    flow_direction_deg = np.degrees(flow_direction_rad)
    flow_direction_deg = (flow_direction_deg + 360.0) % 360.0

    return TerrainDerivatives(
        slope_percent=np.nan_to_num(slope_percent, nan=0.0),
        flow_direction_deg=np.nan_to_num(flow_direction_deg, nan=0.0),
    )
