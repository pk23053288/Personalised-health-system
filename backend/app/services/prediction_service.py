from __future__ import annotations

import json
from pathlib import Path

import joblib
import pandas as pd

from app.config import get_settings
from app.feature_engineering import engineer_features
from app.services.personalization_service import compute_personalization, decision_from_score


class PredictionService:
    def __init__(self):
        self.settings = get_settings()
        self.artifacts_dir = Path(self.settings.artifacts_dir)
        self.risk_model = None
        self.alert_model = None
        self.label_encoder = None
        self.metadata = None
        self.loaded = False
        self.load_artifacts()

    def load_artifacts(self):
        risk_path = self.artifacts_dir / "risk_state_lgbm.joblib"
        alert_path = self.artifacts_dir / "safety_alert_lgbm.joblib"
        encoder_path = self.artifacts_dir / "risk_state_label_encoder.joblib"
        metadata_path = self.artifacts_dir / "model_metadata.json"

        missing = [str(p) for p in [risk_path, alert_path, encoder_path, metadata_path] if not p.exists()]
        if missing:
            print("Model artifacts missing:")
            for m in missing:
                print(" -", m)
            self.loaded = False
            return

        self.risk_model = joblib.load(risk_path)
        self.alert_model = joblib.load(alert_path)
        self.label_encoder = joblib.load(encoder_path)

        with open(metadata_path, "r", encoding="utf-8") as f:
            self.metadata = json.load(f)

        self.loaded = True
        print("Model artifacts loaded successfully.")

    def predict_from_history(self, history_df: pd.DataFrame) -> dict:
        if not self.loaded:
            raise RuntimeError("Model artifacts are not loaded. Copy artifacts into the artifacts folder.")

        if history_df.empty:
            raise ValueError("History dataframe is empty.")

        fe = engineer_features(history_df)
        latest = fe.iloc[[-1]].copy()

        feature_cols = self.metadata["feature_cols"]

        for col in feature_cols:
            if col not in latest.columns:
                latest[col] = 0

        X = latest[feature_cols]

        risk_encoded = int(self.risk_model.predict(X)[0])
        base_risk_state = str(self.label_encoder.inverse_transform([risk_encoded])[0])
        base_alert_probability = float(self.alert_model.predict_proba(X)[0, 1])

        default_alert_threshold = float(
            self.settings.alert_threshold_override
            if self.settings.alert_threshold_override is not None
            else self.metadata.get("alert_threshold", 0.25)
        )
        default_critical_threshold = float(
            self.settings.critical_threshold_override
            if self.settings.critical_threshold_override is not None
            else self.metadata.get("critical_threshold", 0.45)
        )

        personalization = compute_personalization(
            history_df=history_df,
            base_alert_probability=base_alert_probability,
            default_alert_threshold=default_alert_threshold,
            default_critical_threshold=default_critical_threshold,
        )

        final_decision = decision_from_score(
            final_risk_score=personalization["final_risk_score"],
            base_risk_state=base_risk_state,
            alert_threshold=personalization["alert_threshold_used"],
            critical_threshold=personalization["critical_threshold_used"],
        )

        return {
            "base_risk_state": base_risk_state,
            "base_alert_probability": base_alert_probability,
            "personal_anomaly_score": personalization["personal_anomaly_score"],
            "recent_trend_score": personalization["recent_trend_score"],
            "final_risk_score": personalization["final_risk_score"],
            "final_decision": final_decision,
            "personalized": personalization["personalized"],
            "history_days": personalization["history_days"],
            "alert_threshold_used": personalization["alert_threshold_used"],
            "critical_threshold_used": personalization["critical_threshold_used"],
        }


prediction_service = PredictionService()
