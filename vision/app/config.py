"""Vision ayarları: repo kökündeki `.env` dosyası ve ortam değişkenleri."""

from functools import lru_cache
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Kişi sayısının gönderildiği backend.
    backend_url: str = "http://localhost:8000"

    # Yumuşatma: son kaç karenin ortancası alınır, kaç saniyeden eski kare sayılmaz.
    smoothing_window: int = Field(default=5, ge=1)
    smoothing_max_age_sec: float = Field(default=15.0, gt=0)

    # Kamera sayfasının çalıştığı adresler (Vite varsayılanı 5173).
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]


@lru_cache
def get_settings() -> Settings:
    return Settings()
