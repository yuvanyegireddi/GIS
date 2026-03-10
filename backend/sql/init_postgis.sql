CREATE EXTENSION IF NOT EXISTS postgis;

CREATE TABLE IF NOT EXISTS wards (
    id SERIAL PRIMARY KEY,
    name VARCHAR(128) UNIQUE NOT NULL,
    zone VARCHAR(64) NOT NULL,
    population INTEGER NOT NULL DEFAULT 0,
    geom geometry(MULTIPOLYGON, 4326) NOT NULL
);

CREATE TABLE IF NOT EXISTS grid_cells (
    id BIGSERIAL PRIMARY KEY,
    ward_id INTEGER NOT NULL REFERENCES wards(id) ON DELETE CASCADE,
    elevation_m DOUBLE PRECISION NOT NULL,
    slope_pct DOUBLE PRECISION NOT NULL,
    flow_direction_deg DOUBLE PRECISION NOT NULL,
    runoff_coefficient DOUBLE PRECISION NOT NULL,
    drain_capacity_m3 DOUBLE PRECISION NOT NULL,
    rainfall_intensity_mm DOUBLE PRECISION NOT NULL DEFAULT 0,
    river_proximity_m DOUBLE PRECISION NOT NULL,
    historical_flood_weight DOUBLE PRECISION NOT NULL DEFAULT 0.5,
    area_m2 DOUBLE PRECISION NOT NULL DEFAULT 2500,
    geom geometry(POLYGON, 4326) NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_grid_cells_geom ON grid_cells USING GIST (geom);
CREATE INDEX IF NOT EXISTS idx_grid_cells_ward_id ON grid_cells (ward_id);

CREATE TABLE IF NOT EXISTS drainage_assets (
    id SERIAL PRIMARY KEY,
    asset_name VARCHAR(128) NOT NULL,
    asset_type VARCHAR(32) NOT NULL,
    capacity_m3 DOUBLE PRECISION NOT NULL,
    diameter_mm DOUBLE PRECISION,
    status VARCHAR(32) NOT NULL DEFAULT 'active',
    geom geometry(POINT, 4326) NOT NULL
);

CREATE TABLE IF NOT EXISTS rainfall_history (
    id BIGSERIAL PRIMARY KEY,
    observed_at TIMESTAMP NOT NULL,
    station_name VARCHAR(128) NOT NULL,
    rainfall_mm DOUBLE PRECISION NOT NULL,
    geom geometry(POINT, 4326)
);

CREATE TABLE IF NOT EXISTS river_levels (
    id BIGSERIAL PRIMARY KEY,
    observed_at TIMESTAMP NOT NULL,
    station_name VARCHAR(128) NOT NULL,
    level_m DOUBLE PRECISION NOT NULL,
    overflow_threshold_m DOUBLE PRECISION NOT NULL,
    is_overflow BOOLEAN NOT NULL DEFAULT FALSE
);
