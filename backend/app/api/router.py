from fastapi import APIRouter

from app.api.routes.flood import router as flood_router

api_router = APIRouter()
api_router.include_router(flood_router)
