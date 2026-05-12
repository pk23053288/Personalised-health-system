# Personalized Health Monitoring Backend

FastAPI backend for your personalized wearable health monitoring system.

## What it does

- Loads your trained artifacts.
- Stores user profiles in SQLite.
- Stores daily wearable health stats.
- Runs global base model prediction.
- Adapts after user history builds up:
  - starts after 14 days
  - mature personalization after 30 days
- Sends Twilio WhatsApp alerts when risk is critical.

## Required model artifacts

Copy these files from:

```text
D:\Health\Health_Model\artifacts
```

to:

```text
personalized_health_backend\artifacts
```

Required files:

```text
risk_state_lgbm.joblib
safety_alert_lgbm.joblib
risk_state_label_encoder.joblib
model_metadata.json
personalization_template.json
```

## Run

```powershell
cd personalized_health_backend
python -m venv .venv
.\.venv\Scripts\activate
python -m pip install -r requirements.txt
copy .env.example .env
python run_backend.py
```

Open:

```text
http://127.0.0.1:8000/docs
```

## Register user

POST `/users/register`

```json
{
  "name": "Hemant",
  "age": 24,
  "sex": "male",
  "height_cm": 172,
  "weight_kg": 70,
  "baseline_condition": "healthy",
  "activity_level": "moderate",
  "whatsapp_number": "whatsapp:+91XXXXXXXXXX",
  "alerts_enabled": true
}
```

## Add daily reading

POST `/readings/add`

```json
{
  "user_id": 1,
  "date": "2026-04-28",
  "heart_rate_bpm": 92,
  "spo2_percent": 95,
  "systolic_bp": 132,
  "diastolic_bp": 86,
  "glucose_mg_dl": 118,
  "body_temp_c": 37.1,
  "hrv_ms": 38,
  "sleep_hours": 6.2,
  "steps": 5100,
  "exercise_minutes": 20,
  "stress_score": 7.5,
  "irregular_pulse_events": 1
}
```

## Twilio WhatsApp

In `.env`:

```env
ENABLE_TWILIO_WHATSAPP=true
TWILIO_ACCOUNT_SID=ACxxxxxxxxxxxxxxxx
TWILIO_AUTH_TOKEN=xxxxxxxxxxxxxxxx
TWILIO_WHATSAPP_FROM=whatsapp:+14155238886
```

User numbers must be:

```text
whatsapp:+919876543210
```

## Disclaimer

Research/educational prototype only. Not a medical device or clinical diagnosis system.
