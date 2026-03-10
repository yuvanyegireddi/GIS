from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from math import radians, sin, cos, sqrt, atan2
from typing import Any
from urllib.parse import urlencode
from urllib.request import urlopen


@dataclass
class ResolvedArea:
    query: str
    name: str
    latitude: float
    longitude: float


@dataclass
class LiveForecast:
    peak_hourly_precip_mm: float
    total_precip_24h_mm: float
    avg_surface_pressure_hpa: float
    avg_soil_moisture: float
    source: str


def _fetch_json(base_url: str, params: dict[str, Any]) -> dict[str, Any]:
    query = urlencode(params)
    with urlopen(f"{base_url}?{query}", timeout=12) as response:
        return json.loads(response.read().decode("utf-8"))


def resolve_area(query: str) -> ResolvedArea | None:
    payload = _fetch_json(
        "https://geocoding-api.open-meteo.com/v1/search",
        {"name": query, "count": 1, "language": "en", "format": "json"},
    )
    results = payload.get("results") or []
    if not results:
        return None

    top = results[0]
    return ResolvedArea(
        query=query,
        name=str(top.get("name") or query),
        latitude=float(top["latitude"]),
        longitude=float(top["longitude"]),
    )


def fetch_live_forecast(latitude: float, longitude: float) -> LiveForecast:
    payload = _fetch_json(
        "https://api.open-meteo.com/v1/forecast",
        {
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "precipitation,rain,surface_pressure,soil_moisture_0_to_1cm",
            "forecast_days": 2,
            "timezone": "auto",
        },
    )

    hourly = payload.get("hourly") or {}
    times = hourly.get("time") or []
    precipitation = hourly.get("precipitation") or []
    rain = hourly.get("rain") or []
    pressures = hourly.get("surface_pressure") or []
    soil = hourly.get("soil_moisture_0_to_1cm") or []

    now = datetime.now(timezone.utc)
    next_24_precip: list[float] = []
    next_24_rain: list[float] = []
    next_24_pressure: list[float] = []
    next_24_soil: list[float] = []

    for idx, raw_time in enumerate(times):
        dt = datetime.fromisoformat(str(raw_time).replace("Z", "+00:00"))
        if dt < now:
            continue
        if (dt - now).total_seconds() > 24 * 3600:
            break

        next_24_precip.append(float(precipitation[idx]) if idx < len(precipitation) else 0.0)
        next_24_rain.append(float(rain[idx]) if idx < len(rain) else 0.0)
        next_24_pressure.append(float(pressures[idx]) if idx < len(pressures) else 0.0)
        next_24_soil.append(float(soil[idx]) if idx < len(soil) else 0.0)

    hourly_values = next_24_precip or [float(x) for x in precipitation[:24] or [0.0]]
    rain_values = next_24_rain or [float(x) for x in rain[:24] or [0.0]]
    pressure_values = next_24_pressure or [float(x) for x in pressures[:24] or [1013.25]]
    soil_values = next_24_soil or [float(x) for x in soil[:24] or [0.25]]

    return LiveForecast(
        peak_hourly_precip_mm=round(max(hourly_values), 2),
        total_precip_24h_mm=round(sum(rain_values if any(rain_values) else hourly_values), 2),
        avg_surface_pressure_hpa=round(sum(pressure_values) / max(1, len(pressure_values)), 2),
        avg_soil_moisture=round(sum(soil_values) / max(1, len(soil_values)), 4),
        source="Open-Meteo Forecast + Geocoding",
    )


def haversine_distance_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    earth_radius_km = 6371.0
    d_lat = radians(lat2 - lat1)
    d_lon = radians(lon2 - lon1)
    a = sin(d_lat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(d_lon / 2) ** 2
    return 2 * earth_radius_km * atan2(sqrt(a), sqrt(1 - a))
