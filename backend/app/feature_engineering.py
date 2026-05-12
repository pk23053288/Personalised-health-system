from __future__ import annotations

import numpy as np
import pandas as pd


def engineer_features(input_df: pd.DataFrame) -> pd.DataFrame:
    df = input_df.copy()
    df["date"] = pd.to_datetime(df["date"])
    df = df.sort_values(["user_id", "date"]).reset_index(drop=True)

    df["day_of_week"] = df["date"].dt.dayofweek
    df["day_of_month"] = df["date"].dt.day
    df["month"] = df["date"].dt.month
    df["is_weekend"] = (df["day_of_week"] >= 5).astype(int)

    df["pulse_pressure"] = df["systolic_bp"] - df["diastolic_bp"]
    df["map_bp"] = df["diastolic_bp"] + df["pulse_pressure"] / 3.0
    df["shock_index"] = df["heart_rate_bpm"] / (df["systolic_bp"] + 1e-6)
    df["cardio_load"] = df["heart_rate_bpm"] * df["systolic_bp"] / 100.0
    df["sleep_deficit"] = np.maximum(0, 7.5 - df["sleep_hours"])
    df["activity_recovery_ratio"] = df["exercise_minutes"] / (df["stress_score"] + 1.0)
    df["metabolic_pressure"] = (
        0.45 * df["glucose_mg_dl"]
        + 0.25 * df["bmi"]
        + 0.15 * df["stress_score"]
        - 0.15 * df["exercise_minutes"]
    )
    df["oxygen_stress"] = np.maximum(0, 96 - df["spo2_percent"])
    df["temp_stress"] = np.maximum(0, df["body_temp_c"] - 37.2)
    df["hrv_stress"] = np.maximum(0, 45 - df["hrv_ms"])

    vital_cols = [
        "heart_rate_bpm", "spo2_percent", "systolic_bp", "diastolic_bp",
        "glucose_mg_dl", "body_temp_c", "hrv_ms", "sleep_hours",
        "steps", "exercise_minutes", "stress_score", "irregular_pulse_events",
        "pulse_pressure", "map_bp", "shock_index", "cardio_load",
    ]

    new_cols = {}
    for col in vital_cols:
        grp = df.groupby("user_id")[col]
        rolling_mean = grp.transform(lambda s: s.shift(1).rolling(7, min_periods=2).mean())
        rolling_std = grp.transform(lambda s: s.shift(1).rolling(7, min_periods=2).std())
        user_mean = grp.transform(lambda s: s.shift(1).expanding(min_periods=2).mean())
        user_std = grp.transform(lambda s: s.shift(1).expanding(min_periods=2).std())

        new_cols[f"{col}_roll7_mean"] = rolling_mean
        new_cols[f"{col}_roll7_std"] = rolling_std
        new_cols[f"{col}_user_mean"] = user_mean
        new_cols[f"{col}_user_std"] = user_std
        new_cols[f"{col}_delta_user"] = df[col] - user_mean
        new_cols[f"{col}_z_user"] = (df[col] - user_mean) / (user_std + 1e-6)

    df = pd.concat([df, pd.DataFrame(new_cols, index=df.index)], axis=1).copy()

    z_cols = [c for c in df.columns if c.endswith("_z_user")]
    df["personal_anomaly_score"] = df[z_cols].abs().mean(axis=1)
    df["personal_high_anomaly_count"] = (df[z_cols].abs() > 2.0).sum(axis=1)

    numeric_cols = df.select_dtypes(include=[np.number]).columns
    df[numeric_cols] = df[numeric_cols].replace([np.inf, -np.inf], np.nan)

    for col in numeric_cols:
        median = df[col].median()
        if pd.isna(median):
            median = 0.0
        df[col] = df[col].fillna(median)

    return df
