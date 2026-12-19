""".env okuma / ayarlar.

Ayarlar repo kökündeki `.env` dosyasından ve ortam değişkenlerinden okunur;
ortam değişkeni `.env` değerini ezer. Backend hangi klasörden başlatılırsa
başlatılsın göreli SQLite yolu repo köküne göre çözülür.

Karar motorunun eşikleri burada DEĞİL, veritabanındaki `settings`
tablosunda durur; bu dosya yalnızca altyapı ayarlarını tutar.
"""

from functools import lru_cache
from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_DIR = Path(__file__).resolve().parents[2]

_SQLITE_RELATIVE = "sqlite:///./"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    database_url: str = "sqlite:///./data/ecospace.db"
    secret_key: str = "change-me"

    # Yönetici paneli şifresi (K3-06). Boşsa giriş kapalıdır; panelden ayar değiştirilemez.
    admin_password: str = ""
    admin_session_hours: float = 12

    vision_url: str = "http://localhost:8001"

    mqtt_host: str = "localhost"
    mqtt_port: int = 1883

    # MQTT köprüsü ve karar döngüsü. Testler kapatır, böylece gerçek broker'a dokunmaz.
    background_services: bool = True
    # Karar döngüsünün kaç saniyede bir çalıştığı (bekleme süreleri ayarlardan gelir).
    decision_interval_sec: float = 5.0

    # Hava durumu (Open-Meteo, anahtar gerekmez). Varsayılan konum İstanbul; kampüsün konumunu yazın.
    weather_latitude: float = 41.0082
    weather_longitude: float = 28.9784
    weather_cache_min: float = 30

    telegram_bot_token: str = ""
    telegram_chat_id: str = ""  # görevlinin sohbeti: görevler
    telegram_admin_chat_id: str = ""  # yöneticinin sohbeti: uyarılar; boşsa uyarı gitmez

    # Panelin çalıştığı adresler (Vite varsayılanı 5173).
    cors_origins: list[str] = ["http://localhost:5173", "http://127.0.0.1:5173"]

    @property
    def resolved_database_url(self) -> str:
        """Göreli SQLite yolunu repo köküne göre mutlak yola çevirir."""
        if self.database_url.startswith(_SQLITE_RELATIVE):
            relative = self.database_url.removeprefix(_SQLITE_RELATIVE)
            return f"sqlite:///{(ROOT_DIR / relative).as_posix()}"
        return self.database_url


@lru_cache
def get_settings() -> Settings:
    return Settings()
