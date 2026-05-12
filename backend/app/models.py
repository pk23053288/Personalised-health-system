from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, Float, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class User(Base):
    __tablename__ = "users"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    name: Mapped[str] = mapped_column(String(120), nullable=False)

    age: Mapped[int] = mapped_column(Integer, nullable=False)
    sex: Mapped[str] = mapped_column(String(20), nullable=False)
    height_cm: Mapped[float] = mapped_column(Float, nullable=False)
    weight_kg: Mapped[float] = mapped_column(Float, nullable=False)
    bmi: Mapped[float] = mapped_column(Float, nullable=False)

    baseline_condition: Mapped[str] = mapped_column(String(80), default="healthy")
    activity_level: Mapped[str] = mapped_column(String(40), default="moderate")

    whatsapp_number: Mapped[str | None] = mapped_column(String(40), nullable=True)
    alerts_enabled: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class DailyReading(Base):
    __tablename__ = "daily_readings"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    date: Mapped[date] = mapped_column(Date, index=True, nullable=False)

    heart_rate_bpm: Mapped[float] = mapped_column(Float, nullable=False)
    spo2_percent: Mapped[float] = mapped_column(Float, nullable=False)
    systolic_bp: Mapped[float] = mapped_column(Float, nullable=False)
    diastolic_bp: Mapped[float] = mapped_column(Float, nullable=False)
    glucose_mg_dl: Mapped[float] = mapped_column(Float, nullable=False)
    body_temp_c: Mapped[float] = mapped_column(Float, nullable=False)
    hrv_ms: Mapped[float] = mapped_column(Float, nullable=False)
    sleep_hours: Mapped[float] = mapped_column(Float, nullable=False)
    steps: Mapped[int] = mapped_column(Integer, nullable=False)
    exercise_minutes: Mapped[float] = mapped_column(Float, nullable=False)
    stress_score: Mapped[float] = mapped_column(Float, nullable=False)
    irregular_pulse_events: Mapped[int] = mapped_column(Integer, nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)


class PredictionLog(Base):
    __tablename__ = "prediction_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    user_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)
    reading_id: Mapped[int] = mapped_column(Integer, index=True, nullable=False)

    base_risk_state: Mapped[str] = mapped_column(String(40), nullable=False)
    base_alert_probability: Mapped[float] = mapped_column(Float, nullable=False)
    personal_anomaly_score: Mapped[float] = mapped_column(Float, nullable=False)
    recent_trend_score: Mapped[float] = mapped_column(Float, nullable=False)
    final_risk_score: Mapped[float] = mapped_column(Float, nullable=False)
    final_decision: Mapped[str] = mapped_column(String(40), nullable=False)

    personalized: Mapped[bool] = mapped_column(Boolean, default=False)
    history_days: Mapped[int] = mapped_column(Integer, default=0)

    whatsapp_sent: Mapped[bool] = mapped_column(Boolean, default=False)
    whatsapp_status: Mapped[str | None] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)
