from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, Field


class UserCreate(BaseModel):
    name: str
    age: int = Field(..., ge=1, le=120)
    sex: str = Field(..., examples=["male", "female"])
    height_cm: float = Field(..., gt=50, lt=260)
    weight_kg: float = Field(..., gt=10, lt=300)
    baseline_condition: str = "healthy"
    activity_level: str = "moderate"
    whatsapp_number: Optional[str] = Field(default=None, description="Use format whatsapp:+91XXXXXXXXXX")
    alerts_enabled: bool = True


class UserOut(BaseModel):
    id: int
    name: str
    age: int
    sex: str
    height_cm: float
    weight_kg: float
    bmi: float
    baseline_condition: str
    activity_level: str
    whatsapp_number: Optional[str]
    alerts_enabled: bool
    created_at: datetime

    class Config:
        from_attributes = True


class DailyReadingCreate(BaseModel):
    user_id: int
    date: date

    heart_rate_bpm: float
    spo2_percent: float
    systolic_bp: float
    diastolic_bp: float
    glucose_mg_dl: float
    body_temp_c: float
    hrv_ms: float
    sleep_hours: float
    steps: int
    exercise_minutes: float
    stress_score: float
    irregular_pulse_events: int = 0


class ReadingOut(BaseModel):
    id: int
    user_id: int
    date: date

    heart_rate_bpm: float
    spo2_percent: float
    systolic_bp: float
    diastolic_bp: float
    glucose_mg_dl: float
    body_temp_c: float
    hrv_ms: float
    sleep_hours: float
    steps: int
    exercise_minutes: float
    stress_score: float
    irregular_pulse_events: int
    created_at: datetime

    class Config:
        from_attributes = True


class PredictionOut(BaseModel):
    reading_id: int
    user_id: int
    base_risk_state: str
    base_alert_probability: float
    personal_anomaly_score: float
    recent_trend_score: float
    final_risk_score: float
    final_decision: str
    personalized: bool
    history_days: int
    alert_threshold_used: float
    critical_threshold_used: float
    whatsapp_sent: bool
    whatsapp_status: Optional[str]


class AddReadingResponse(BaseModel):
    reading: ReadingOut
    prediction: PredictionOut


class HealthStatus(BaseModel):
    status: str
    model_loaded: bool
    artifacts_dir: str
