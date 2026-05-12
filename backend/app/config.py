from functools import lru_cache
from typing import Optional

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = "Personalized Health Monitoring Backend"
    database_url: str = "sqlite:///./health_monitoring.db"
    artifacts_dir: str = "artifacts"

    enable_twilio_whatsapp: bool = False
    twilio_account_sid: str = ""
    twilio_auth_token: str = ""
    twilio_whatsapp_from: str = "whatsapp:+14155238886"

    alert_threshold_override: Optional[float] = None
    critical_threshold_override: Optional[float] = None

    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")


@lru_cache
def get_settings() -> Settings:
    return Settings()
