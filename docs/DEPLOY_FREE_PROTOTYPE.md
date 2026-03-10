# Free Prototype Deployment (Vercel + Render + Supabase)

This guide deploys the current project as a public prototype with the lowest cost setup.

## 1) Create Supabase Postgres (with PostGIS)

1. Create a Supabase project.
2. Open SQL Editor and run [`backend/sql/init_postgis.sql`](../backend/sql/init_postgis.sql).
3. Copy connection values from Supabase:
   - host
   - port
   - database
   - user
   - password

## 2) Deploy Backend on Render

1. Create a new Render Web Service from this repo.
2. Use Docker deploy (`backend/Dockerfile`).
3. Set service root directory to `backend` if Render asks.
4. Add environment variables:

```env
APP_ENV=prod
POSTGRES_USER=<supabase_user>
POSTGRES_PASSWORD=<supabase_password>
POSTGRES_DB=<supabase_db>
POSTGRES_HOST=<supabase_host>
POSTGRES_PORT=<supabase_port>
DEFAULT_RAINFALL_MM=100
HOTSPOT_THRESHOLD=75
YAMUNA_LEVEL_M=205.5
YAMUNA_OVERFLOW_THRESHOLD_M=205.0
CORS_ORIGINS=https://<your-vercel-app>.vercel.app
```

5. Deploy and confirm:
   - `https://<render-service>.onrender.com/health`
   - `https://<render-service>.onrender.com/docs`

## 3) Seed Data on Backend

After first backend deploy, open Render Shell and run:

```bash
python -m scripts.seed_data --max-cells 45000
```

Then check:

```text
GET https://<render-service>.onrender.com/api/v1/predictive/pre-monsoon?target_hotspots=2500&lead_hours=24
```

## 4) Deploy Frontend on Vercel

1. Import repo in Vercel.
2. Set root directory to `frontend`.
3. Build command: `npm run build`
4. Output directory: `dist`
5. Add environment variables:

```env
VITE_CESIUM_ION_TOKEN=<your_cesium_ion_token>
VITE_API_BASE_URL=https://<render-service>.onrender.com/api/v1
```

6. Deploy and open the Vercel URL.

## 5) Prototype Verification Checklist

1. Frontend loads map and charts.
2. `/docs` shows all APIs including `/predictive/pre-monsoon`.
3. Predictive endpoint returns:
   - `summary.detected_hotspots`
   - `ward_readiness` (with `priority_rank`)
   - `hotspots` (3D-ready geometry/extrusion)

## Notes

- Free-tier availability depends on account and provider policy at deploy time.
- Cold starts are expected on low-cost/free plans.
- This setup is suitable for demos, hackathons, and pilot validations, not production emergency operations.
