# Urban Flood Intelligence System - Delhi

Production-grade starter implementation for GIS-integrated urban flood intelligence with 3D scenario simulation.

## Capabilities
- 50m x 50m Delhi grid model stored in PostGIS.
- Cell-level hydrology simulation (runoff, water depth, risk score 0-100).
- Micro-hotspot detection (`risk > 75`).
- Ward-level Pre-Monsoon Readiness Score (`100 - average risk`).
- Predictive pre-monsoon engine that fuses historical rainfall, terrain slope/elevation, drainage network efficiency, and river overflow likelihood.
- Dynamic hotspot thresholding to identify at least the requested hotspot target (default `2,500` micro-hotspots).
- Yamuna overflow threshold logic integrated into risk model.
- FastAPI endpoints for simulation, hotspots, ward readiness, and grid detail.
- React dashboard with Cesium 3D view, scenario sliders, and Chart.js analytics.

## Project Structure
- `backend/`: FastAPI app, services, DB models, SQL init, seed scripts.
- `frontend/`: React + Cesium dashboard.
- `data/mock/`: sample rainfall, drainage, and river-level data.
- `docker-compose.yml`: one-command local stack.

## API Endpoints
- `GET /api/v1/simulate?rainfall=100&yamuna_level=205.5`
- `GET /api/v1/wards/readiness?rainfall=100&yamuna_level=205.5`
- `GET /api/v1/hotspots?rainfall=100&yamuna_level=205.5`
- `GET /api/v1/grid/{id}?rainfall=100&yamuna_level=205.5`
- `GET /api/v1/predictive/pre-monsoon?target_hotspots=2500&lead_hours=24&yamuna_level=205.5`
- Unversioned aliases are also exposed:
  - `/simulate`, `/wards/readiness`, `/hotspots`, `/grid/{id}`
  - `/predictive/pre-monsoon`

## Hydrology Model
Per grid cell:
- `Runoff (m3) = (Rainfall_mm / 1000) * RunoffCoefficient * SurfaceArea_m2`
- `WaterDepth (m) = max(0, (Runoff - DrainCapacity) / SurfaceArea)`
- `RiskScore (0-100)` from weighted components:
  - low elevation risk
  - drain deficiency
  - river proximity
  - historical flood weight
  - Yamuna overflow boost when `yamuna_level >= overflow_threshold`

## Pre-Monsoon Predictive Model
- Forecast rainfall derived from historical station rainfall (`data/mock/rainfall_history.json`) and lead horizon.
- Drainage efficiency computed from active vs maintenance drainage assets (`data/mock/drainage_assets.json`).
- Overflow likelihood computed from observed river level records (`data/mock/river_levels.json`) and projected Yamuna level.
- Cell risk prediction combines:
  - low elevation susceptibility
  - low slope pooling tendency
  - runoff vs effective drainage deficiency
  - river overflow exposure
  - historical flood propensity
- Ward-level readiness includes:
  - readiness score
  - hotspot density
  - projected average water depth
  - priority rank and suggested pump/crew deployment

## Quick Start (Docker)
1. `docker compose up -d --build`
2. Seed data:
   - `docker compose exec backend python -m scripts.seed_data --max-cells 45000`
3. Open:
   - API docs: `http://localhost:8000/docs`
   - Dashboard: `http://localhost:5173`

## Quick Start (Without Docker)
1. Start PostgreSQL + PostGIS locally and create DB `urban_flood`.
2. Apply SQL: `psql -U gis -d urban_flood -f backend/sql/init_postgis.sql`
3. Backend:
   - `cd backend`
   - `python -m venv .venv`
   - `.venv\\Scripts\\activate`
   - `pip install -r requirements.txt`
   - copy `.env.example` to `.env` and set DB host/credentials
   - `python -m scripts.seed_data --max-cells 45000`
   - `uvicorn app.main:app --reload --port 8000`
4. Frontend:
   - `cd frontend`
   - `npm install`
   - copy `.env.example` to `.env` and set `VITE_CESIUM_ION_TOKEN`
   - `npm run dev`

## Scalability Notes
- Grid and ward tables indexed for spatial and ward queries.
- Service layer isolated for future ML integration (XGBoost risk calibration).
- Can be extended with live IMD rainfall feeds and pump telemetry ingestion.

## Suggested Production Hardening
- Add Redis cache for repeated scenario simulations.
- Add Celery workers for large raster preprocessing.
- Add authentication and role-based dashboard access.
- Add automated regression tests for model output drift.

## Deploy Prototype
- Free-tier deployment playbook: [docs/DEPLOY_FREE_PROTOTYPE.md](docs/DEPLOY_FREE_PROTOTYPE.md)
