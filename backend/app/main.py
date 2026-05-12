from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.database import Base, engine
from app.routers import health, readings, users
from app.services.prediction_service import prediction_service

settings = get_settings()

Base.metadata.create_all(bind=engine)

app = FastAPI(
    title=settings.app_name,
    version="1.0.0",
    description="Personalized wearable health monitoring backend.",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(health.router)
app.include_router(users.router)
app.include_router(readings.router)


@app.get("/")
def root():
    return {
        "message": "Personalized Health Monitoring Backend is running",
        "docs": "/docs",
        "model_loaded": prediction_service.loaded,
    }
