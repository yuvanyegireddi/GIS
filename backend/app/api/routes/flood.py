from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.db.session import get_db
from app.schemas import (
    GridCellDetail,
    PredictiveEngineResponse,
    SimulationCellFeature,
    SimulationResponse,
    WardReadiness,
)
from app.services import (
    grid_cell_detail,
    hotspot_cells,
    list_available_areas,
    run_pre_monsoon_prediction,
    simulate_cells,
    ward_readiness,
)

router = APIRouter()
settings = get_settings()


@router.get("/simulate", response_model=SimulationResponse)
def run_simulation(
    rainfall: float = Query(default=settings.default_rainfall_mm, ge=0.0, le=500.0),
    yamuna_level: float = Query(default=settings.yamuna_level_m, ge=190.0, le=215.0),
    sample_size: int = Query(default=8000, ge=100, le=50000),
    db: Session = Depends(get_db),
):
    return simulate_cells(db, rainfall_mm=rainfall, yamuna_level_m=yamuna_level, sample_size=sample_size)


@router.get("/wards/readiness", response_model=list[WardReadiness])
def get_ward_readiness(
    rainfall: float = Query(default=settings.default_rainfall_mm, ge=0.0, le=500.0),
    yamuna_level: float = Query(default=settings.yamuna_level_m, ge=190.0, le=215.0),
    db: Session = Depends(get_db),
):
    return ward_readiness(db, rainfall_mm=rainfall, yamuna_level_m=yamuna_level)


@router.get("/hotspots", response_model=list[SimulationCellFeature])
def get_hotspots(
    rainfall: float = Query(default=settings.default_rainfall_mm, ge=0.0, le=500.0),
    yamuna_level: float = Query(default=settings.yamuna_level_m, ge=190.0, le=215.0),
    db: Session = Depends(get_db),
):
    return hotspot_cells(db, rainfall_mm=rainfall, yamuna_level_m=yamuna_level)


@router.get("/grid/{grid_id}", response_model=GridCellDetail)
def get_grid_cell(
    grid_id: int,
    rainfall: float = Query(default=settings.default_rainfall_mm, ge=0.0, le=500.0),
    yamuna_level: float = Query(default=settings.yamuna_level_m, ge=190.0, le=215.0),
    db: Session = Depends(get_db),
):
    result = grid_cell_detail(db, grid_id=grid_id, rainfall_mm=rainfall, yamuna_level_m=yamuna_level)
    if not result:
        raise HTTPException(status_code=404, detail="Grid cell not found")
    return result


@router.get("/predictive/pre-monsoon", response_model=PredictiveEngineResponse)
def get_pre_monsoon_prediction(
    target_hotspots: int = Query(default=2500, ge=100, le=50000),
    lead_hours: int = Query(default=24, ge=6, le=168),
    yamuna_level: float | None = Query(default=None, ge=190.0, le=215.0),
    area_query: str | None = Query(default=None, min_length=1, max_length=128),
    radius_km: float = Query(default=3.0, ge=0.5, le=20.0),
    db: Session = Depends(get_db),
):
    return run_pre_monsoon_prediction(
        db,
        target_hotspots=target_hotspots,
        lead_hours=lead_hours,
        yamuna_level_m=yamuna_level,
        area_query=area_query,
        radius_km=radius_km,
    )


@router.get("/predictive/areas", response_model=list[str])
def get_available_areas(db: Session = Depends(get_db)):
    return list_available_areas(db)
