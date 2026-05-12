from fastapi import APIRouter

from app.config import get_settings
from app.schemas import HealthStatus
from app.services.prediction_service import prediction_service

router = APIRouter(prefix="/health", tags=["health"])


@router.get("", response_model=HealthStatus)
def health():
    settings = get_settings()
    return HealthStatus(status="ok", model_loaded=prediction_service.loaded, artifacts_dir=settings.artifacts_dir)
