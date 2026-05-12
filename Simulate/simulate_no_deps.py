import json, random, time, urllib.request
from datetime import date, timedelta

API = "http://127.0.0.1:8000"
WHATSAPP = "whatsapp:+919661835618"  # change this

def post(path, data):
    req = urllib.request.Request(
        API + path,
        data=json.dumps(data).encode(),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req) as r:
        return json.loads(r.read().decode())

def get(path):
    with urllib.request.urlopen(API + path) as r:
        return json.loads(r.read().decode())

print("Checking backend...")
print(get("/health"))

user = post("/users/register", {
    "name": "Emergency Test Patient",
    "age": 42,
    "sex": "male",
    "height_cm": 173,
    "weight_kg": 78,
    "baseline_condition": "healthy",
    "activity_level": "moderate",
    "whatsapp_number": WHATSAPP,
    "alerts_enabled": True
})

user_id = user["id"]
print("Registered user:", user_id)

start = date.today() - timedelta(days=37)

for i in range(35):
    d = start + timedelta(days=i)
    payload = {
        "user_id": user_id,
        "date": d.isoformat(),
        "heart_rate_bpm": round(random.gauss(72, 4), 1),
        "spo2_percent": round(random.gauss(97.4, 0.5), 1),
        "systolic_bp": round(random.gauss(119, 6), 1),
        "diastolic_bp": round(random.gauss(77, 4), 1),
        "glucose_mg_dl": round(random.gauss(96, 8), 1),
        "body_temp_c": round(random.gauss(36.7, 0.12), 2),
        "hrv_ms": round(random.gauss(56, 7), 1),
        "sleep_hours": round(random.gauss(7.2, 0.5), 2),
        "steps": int(max(2500, random.gauss(7600, 1200))),
        "exercise_minutes": round(max(0, random.gauss(34, 10)), 1),
        "stress_score": round(min(10, max(0, random.gauss(4.2, 1.0))), 1),
        "irregular_pulse_events": 0
    }

    res = post("/readings/add", payload)

    if i in [0, 6, 13, 29, 34]:
        p = res["prediction"]
        print(f"Day {i+1}: decision={p['final_decision']} score={p['final_risk_score']:.3f} personalized={p['personalized']}")

    time.sleep(0.3)

print("\nInjecting emergency reading...")

emergency = {
    "user_id": user_id,
    "date": (start + timedelta(days=36)).isoformat(),
    "heart_rate_bpm": 132,
    "spo2_percent": 88,
    "systolic_bp": 176,
    "diastolic_bp": 112,
    "glucose_mg_dl": 218,
    "body_temp_c": 39.2,
    "hrv_ms": 12,
    "sleep_hours": 2.1,
    "steps": 300,
    "exercise_minutes": 0,
    "stress_score": 9.8,
    "irregular_pulse_events": 7
}

res = post("/readings/add", emergency)
p = res["prediction"]

print("\n=== EMERGENCY RESULT ===")
print(json.dumps(p, indent=2))

if p["final_decision"] == "critical" and p["whatsapp_sent"]:
    print("\nSUCCESS: Critical emergency triggered and WhatsApp was sent.")
elif p["final_decision"] == "critical":
    print("\nCritical triggered, but WhatsApp not sent. Check Twilio backend .env and sandbox join.")
else:
    print("\nEmergency did not reach critical. Lower backend thresholds.")
