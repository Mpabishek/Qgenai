from fastapi import APIRouter

from app.api.v1.health import router as health_router
from app.api.v1.practice import router as practice_router
from app.api.v1.tutor import router as tutor_router


api_router = APIRouter()

api_router.include_router(health_router)
api_router.include_router(practice_router)
api_router.include_router(tutor_router)
