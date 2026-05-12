from __future__ import annotations

import os
import random
import time
from datetime import date, timedelta

import requests
from dotenv import load_dotenv
from rich.console import Console
from rich.panel import Panel
from rich.table import Table

load_dotenv()

console = Console()

API_BASE_URL = os.getenv("API_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
BASELINE_DAYS = int(os.getenv("BASELINE_DAYS", "35"))
STREAM_DELAY_SECONDS = float(os.getenv("STREAM_DELAY_SECONDS", "0.5"))

random.seed(42)


def api(method: str, path: str, json_data: dict | None = None):
    url = f"{API_BASE_URL}{path}"
    res = requests.request(method, url, json=json_data, timeout=30)
    try:
        data = res.json()
    except Exception:
        data = res.text

    if not res.ok:
        raise RuntimeError(f"{method} {path} failed: {res.status_code} {data}")

    return data


def check_backend():
    console.print(Panel.fit("Checking backend health...", style="cyan"))
    data = api("GET", "/health")

    if not data.get("model_loaded"):
        raise RuntimeError(
            "Backend is running but model_loaded=false. "
            "Copy trained artifacts into backend/artifacts and restart backend."
        )

    console.print(f"[green]Backend OK[/green]: {data}")


def register_user() -> dict:
    payload = {
        "name": os.getenv("SIM_USER_NAME", "Emergency Test Patient"),
        "age": int(os.getenv("SIM_USER_AGE", "42")),
        "sex": os.getenv("SIM_USER_SEX", "male"),
        "height_cm": float(os.getenv("SIM_USER_HEIGHT_CM", "173")),
        "weight_kg": float(os.getenv("SIM_USER_WEIGHT_KG", "78")),
        "baseline_condition": os.getenv("SIM_USER_BASELINE_CONDITION", "healthy"),
        "activity_level": os.getenv("SIM_USER_ACTIVITY_LEVEL", "moderate"),
        "whatsapp_number": os.getenv("SIM_USER_WHATSAPP", "whatsapp:+91XXXXXXXXXX"),
        "alerts_enabled": True,
    }

    console.print(Panel.fit("Registering simulated wearable user...", style="cyan"))
    user = api("POST", "/users/register", payload)
    console.print(f"[green]Registered user[/green]: id={user['id']} name={user['name']}")
    return user


def normal_reading(user_id: int, d: date, day_index: int) -> dict:
    # A realistic stable baseline with small biological variation.
    return {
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
        "irregular_pulse_events": 0 if random.random() < 0.88 else 1,
    }


def deteriorating_reading(user_id: int, d: date) -> dict:
    # A mild warning case before the emergency.
    return {
        "user_id": user_id,
        "date": d.isoformat(),
        "heart_rate_bpm": 104,
        "spo2_percent": 94,
        "systolic_bp": 142,
        "diastolic_bp": 91,
        "glucose_mg_dl": 142,
        "body_temp_c": 37.5,
        "hrv_ms": 31,
        "sleep_hours": 4.8,
        "steps": 1800,
        "exercise_minutes": 0,
        "stress_score": 8.0,
        "irregular_pulse_events": 2,
    }


def emergency_reading(user_id: int, d: date) -> dict:
    # Designed to trigger final_decision = critical.
    return {
        "user_id": user_id,
        "date": d.isoformat(),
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
        "irregular_pulse_events": 7,
    }


def send_reading(payload: dict) -> dict:
    return api("POST", "/readings/add", payload)


def print_prediction(title: str, response: dict):
    p = response["prediction"]
    r = response["reading"]

    table = Table(title=title)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")

    table.add_row("Date", str(r["date"]))
    table.add_row("Base State", p["base_risk_state"])
    table.add_row("Base Alert Probability", f"{p['base_alert_probability']:.3f}")
    table.add_row("Personal Anomaly", f"{p['personal_anomaly_score']:.3f}")
    table.add_row("Trend Score", f"{p['recent_trend_score']:.3f}")
    table.add_row("Final Risk Score", f"{p['final_risk_score']:.3f}")
    table.add_row("Final Decision", p["final_decision"])
    table.add_row("Personalized", str(p["personalized"]))
    table.add_row("History Days", str(p["history_days"]))
    table.add_row("WhatsApp Sent", str(p["whatsapp_sent"]))
    table.add_row("WhatsApp Status", str(p["whatsapp_status"]))

    style = "red" if p["final_decision"] == "critical" else "yellow" if p["final_decision"] == "warning" else "green"
    console.print(table, style=style)


def main():
    console.print(
        Panel(
            "[bold]Real-Time Wearable Simulation[/bold]\n"
            "Normal baseline stream → deterioration → emergency → WhatsApp alert",
            style="bold magenta",
        )
    )

    check_backend()
    user = register_user()
    user_id = user["id"]

    start = date.today() - timedelta(days=BASELINE_DAYS + 2)

    console.print(Panel.fit(f"Streaming {BASELINE_DAYS} baseline days...", style="cyan"))

    last_response = None
    for i in range(BASELINE_DAYS):
        payload = normal_reading(user_id, start + timedelta(days=i), i)
        try:
            last_response = send_reading(payload)
        except RuntimeError as e:
            # If date conflict occurs from re-running, show a useful message.
            console.print(f"[red]{e}[/red]")
            console.print("[yellow]Tip: register creates a new user each run, so this should not happen unless backend DB was edited manually.[/yellow]")
            raise

        if i in [0, 6, 13, 29, BASELINE_DAYS - 1]:
            print_prediction(f"Baseline Day {i + 1}", last_response)

        time.sleep(STREAM_DELAY_SECONDS)

    console.print(Panel.fit("Injecting deterioration reading...", style="yellow"))
    warning_payload = deteriorating_reading(user_id, start + timedelta(days=BASELINE_DAYS))
    warning_response = send_reading(warning_payload)
    print_prediction("Pre-Emergency Deterioration", warning_response)
    time.sleep(STREAM_DELAY_SECONDS)

    console.print(Panel.fit("Injecting EMERGENCY reading. WhatsApp should be triggered if Twilio is enabled.", style="bold red"))
    emergency_payload = emergency_reading(user_id, start + timedelta(days=BASELINE_DAYS + 1))
    emergency_response = send_reading(emergency_payload)
    print_prediction("Emergency Event", emergency_response)

    p = emergency_response["prediction"]

    if p["final_decision"] != "critical":
        console.print(
            Panel(
                "Emergency did not become critical. For simulation, lower backend thresholds in backend .env:\n"
                "ALERT_THRESHOLD_OVERRIDE=0.15\n"
                "CRITICAL_THRESHOLD_OVERRIDE=0.30\n"
                "Then restart backend and rerun simulator.",
                style="yellow",
            )
        )
    elif not p["whatsapp_sent"]:
        console.print(
            Panel(
                "Critical decision happened, but WhatsApp was not sent.\n"
                "Check backend .env:\n"
                "ENABLE_TWILIO_WHATSAPP=true\n"
                "TWILIO_ACCOUNT_SID=...\n"
                "TWILIO_AUTH_TOKEN=...\n"
                "TWILIO_WHATSAPP_FROM=whatsapp:+14155238886\n"
                "Also make sure SIM_USER_WHATSAPP is a real joined sandbox number.",
                style="yellow",
            )
        )
    else:
        console.print(Panel("[bold green]SUCCESS: Emergency triggered and WhatsApp was sent.[/bold green]", style="green"))


if __name__ == "__main__":
    main()
