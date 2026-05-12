from __future__ import annotations

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import DailyReading, PredictionLog, User
from app.schemas import AddReadingResponse, DailyReadingCreate, PredictionOut, ReadingOut
from app.services.prediction_service import prediction_service
from app.services.twilio_service import send_whatsapp_alert

router = APIRouter(prefix="/readings", tags=["readings"])


def encode_condition(value: str) -> int:
    return {
        "healthy": 0,
        "hypertension_risk": 1,
        "cardiac_risk": 2,
        "diabetes_risk": 3,
        "stress_risk": 4,
    }.get(value, 0)


def encode_activity(value: str) -> int:
    return {"low": 0, "moderate": 1, "high": 2}.get(value, 1)


def encode_sex(value: str) -> int:
    return 0 if value.lower() == "female" else 1


def build_history_df(db: Session, user: User) -> pd.DataFrame:
    rows = (
        db.query(DailyReading)
        .filter(DailyReading.user_id == user.id)
        .order_by(DailyReading.date.asc())
        .all()
    )

    data = []
    for r in rows:
        data.append(
            {
                "user_id": str(user.id),
                "date": r.date,
                "heart_rate_bpm": r.heart_rate_bpm,
                "spo2_percent": r.spo2_percent,
                "systolic_bp": r.systolic_bp,
                "diastolic_bp": r.diastolic_bp,
                "glucose_mg_dl": r.glucose_mg_dl,
                "body_temp_c": r.body_temp_c,
                "hrv_ms": r.hrv_ms,
                "sleep_hours": r.sleep_hours,
                "steps": r.steps,
                "exercise_minutes": r.exercise_minutes,
                "stress_score": r.stress_score,
                "irregular_pulse_events": r.irregular_pulse_events,
                "age": user.age,
                "sex": encode_sex(user.sex),
                "height_cm": user.height_cm,
                "weight_kg": user.weight_kg,
                "bmi": user.bmi,
                "baseline_condition": encode_condition(user.baseline_condition),
                "activity_level": encode_activity(user.activity_level),
            }
        )

    return pd.DataFrame(data)


@router.post("/add", response_model=AddReadingResponse)
def add_reading(payload: DailyReadingCreate, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.id == payload.user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")

    existing = (
        db.query(DailyReading)
        .filter(DailyReading.user_id == payload.user_id, DailyReading.date == payload.date)
        .first()
    )
    if existing:
        raise HTTPException(status_code=409, detail="Reading for this user and date already exists.")

    reading = DailyReading(
        user_id=payload.user_id,
        date=payload.date,
        heart_rate_bpm=payload.heart_rate_bpm,
        spo2_percent=payload.spo2_percent,
        systolic_bp=payload.systolic_bp,
        diastolic_bp=payload.diastolic_bp,
        glucose_mg_dl=payload.glucose_mg_dl,
        body_temp_c=payload.body_temp_c,
        hrv_ms=payload.hrv_ms,
        sleep_hours=payload.sleep_hours,
        steps=payload.steps,
        exercise_minutes=payload.exercise_minutes,
        stress_score=payload.stress_score,
        irregular_pulse_events=payload.irregular_pulse_events,
    )

    db.add(reading)
    db.commit()
    db.refresh(reading)

    history_df = build_history_df(db, user)

    try:
        pred = prediction_service.predict_from_history(history_df)
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))

    whatsapp_sent = False
    whatsapp_status = "No WhatsApp alert needed"

    if pred["final_decision"] == "critical" and user.alerts_enabled:
        whatsapp_sent, whatsapp_status = send_whatsapp_alert(
            to_number=user.whatsapp_number,
            user_name=user.name,
            final_decision=pred["final_decision"],
            final_risk_score=pred["final_risk_score"],
            base_risk_state=pred["base_risk_state"],
        )

    log = PredictionLog(
        user_id=user.id,
        reading_id=reading.id,
        base_risk_state=pred["base_risk_state"],
        base_alert_probability=pred["base_alert_probability"],
        personal_anomaly_score=pred["personal_anomaly_score"],
        recent_trend_score=pred["recent_trend_score"],
        final_risk_score=pred["final_risk_score"],
        final_decision=pred["final_decision"],
        personalized=pred["personalized"],
        history_days=pred["history_days"],
        whatsapp_sent=whatsapp_sent,
        whatsapp_status=whatsapp_status,
    )

    db.add(log)
    db.commit()

    return AddReadingResponse(
        reading=ReadingOut.model_validate(reading),
        prediction=PredictionOut(
            reading_id=reading.id,
            user_id=user.id,
            base_risk_state=pred["base_risk_state"],
            base_alert_probability=pred["base_alert_probability"],
            personal_anomaly_score=pred["personal_anomaly_score"],
            recent_trend_score=pred["recent_trend_score"],
            final_risk_score=pred["final_risk_score"],
            final_decision=pred["final_decision"],
            personalized=pred["personalized"],
            history_days=pred["history_days"],
            alert_threshold_used=pred["alert_threshold_used"],
            critical_threshold_used=pred["critical_threshold_used"],
            whatsapp_sent=whatsapp_sent,
            whatsapp_status=whatsapp_status,
        ),
    )


@router.get("/user/{user_id}", response_model=list[ReadingOut])
def get_user_readings(user_id: int, db: Session = Depends(get_db)):
    return (
        db.query(DailyReading)
        .filter(DailyReading.user_id == user_id)
        .order_by(DailyReading.date.asc())
        .all()
    )
