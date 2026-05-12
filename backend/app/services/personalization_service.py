from __future__ import annotations

import numpy as np
import pandas as pd

RAW_COLS = [
    "heart_rate_bpm",
    "spo2_percent",
    "systolic_bp",
    "diastolic_bp",
    "glucose_mg_dl",
    "body_temp_c",
    "hrv_ms",
    "sleep_hours",
    "steps",
    "exercise_minutes",
    "stress_score",
    "irregular_pulse_events",
]


def compute_personalization(history_df: pd.DataFrame, base_alert_probability: float, default_alert_threshold: float, default_critical_threshold: float) -> dict:
    history_days = int(history_df["date"].nunique()) if len(history_df) else 0
    personalized = history_days >= 14

    if history_days < 2:
        return {
            "personalized": False,
            "history_days": history_days,
            "personal_anomaly_score": 0.0,
            "recent_trend_score": 0.0,
            "final_risk_score": float(base_alert_probability),
            "alert_threshold_used": float(default_alert_threshold),
            "critical_threshold_used": float(default_critical_threshold),
        }

    df = history_df.sort_values("date").copy()
    current = df.iloc[-1]
    past = df.iloc[:-1].tail(30)

    if len(past) < 2:
        return {
            "personalized": False,
            "history_days": history_days,
            "personal_anomaly_score": 0.0,
            "recent_trend_score": 0.0,
            "final_risk_score": float(base_alert_probability),
            "alert_threshold_used": float(default_alert_threshold),
            "critical_threshold_used": float(default_critical_threshold),
        }

    z_scores = []
    for col in RAW_COLS:
        mean = float(past[col].mean())
        std = float(past[col].std())
        if std < 1e-6:
            std = 1.0
        z_scores.append(min(abs((float(current[col]) - mean) / std), 5.0))

    anomaly_norm = float(np.clip(float(np.mean(z_scores)) / 3.0, 0.0, 1.0))

    trend_cols = ["heart_rate_bpm", "systolic_bp", "diastolic_bp", "glucose_mg_dl", "stress_score"]
    recovery_cols = ["spo2_percent", "hrv_ms", "sleep_hours"]

    recent = df.tail(7)
    previous = df.iloc[:-7].tail(14)

    if len(recent) >= 3 and len(previous) >= 3:
        risk_trends = []
        for col in trend_cols:
            prev_mean = float(previous[col].mean())
            rec_mean = float(recent[col].mean())
            prev_std = float(previous[col].std()) or 1.0
            risk_trends.append(max(0.0, (rec_mean - prev_mean) / prev_std))

        recovery_trends = []
        for col in recovery_cols:
            prev_mean = float(previous[col].mean())
            rec_mean = float(recent[col].mean())
            prev_std = float(previous[col].std()) or 1.0
            recovery_trends.append(max(0.0, (prev_mean - rec_mean) / prev_std))

        trend_score = float(np.clip(float(np.mean(risk_trends + recovery_trends)) / 3.0, 0.0, 1.0))
    else:
        trend_score = 0.0

    if personalized:
        final_risk = 0.70 * float(base_alert_probability) + 0.20 * anomaly_norm + 0.10 * trend_score

        if history_days >= 30:
            risk_proxy = []
            for _, row in past.iterrows():
                proxy = 0.0
                proxy += max(0, row["heart_rate_bpm"] - 95) / 25
                proxy += max(0, 94 - row["spo2_percent"]) / 4
                proxy += max(0, row["systolic_bp"] - 140) / 28
                proxy += max(0, row["glucose_mg_dl"] - 145) / 55
                proxy += max(0, 35 - row["hrv_ms"]) / 35
                proxy += max(0, row["stress_score"] - 7) / 4
                risk_proxy.append(min(proxy / 3.0, 1.0))

            user_mean = float(np.mean(risk_proxy)) if risk_proxy else 0.0
            user_std = float(np.std(risk_proxy)) if risk_proxy else 0.0
            alert_threshold = max(default_alert_threshold, user_mean + 1.25 * user_std)
            critical_threshold = max(default_critical_threshold, user_mean + 2.00 * user_std)
        else:
            alert_threshold = default_alert_threshold
            critical_threshold = default_critical_threshold
    else:
        final_risk = float(base_alert_probability)
        alert_threshold = default_alert_threshold
        critical_threshold = default_critical_threshold

    return {
        "personalized": bool(personalized),
        "history_days": history_days,
        "personal_anomaly_score": float(anomaly_norm),
        "recent_trend_score": float(trend_score),
        "final_risk_score": float(np.clip(final_risk, 0.0, 1.0)),
        "alert_threshold_used": float(np.clip(alert_threshold, 0.15, 0.80)),
        "critical_threshold_used": float(np.clip(critical_threshold, 0.30, 0.90)),
    }


def decision_from_score(final_risk_score: float, base_risk_state: str, alert_threshold: float, critical_threshold: float) -> str:
    if final_risk_score >= critical_threshold:
        return "critical"
    if final_risk_score >= alert_threshold:
        return "warning"
    if base_risk_state == "watch":
        return "watch"
    if base_risk_state == "warning":
        return "warning"
    return "normal"
