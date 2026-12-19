"""Hava durumu (K2-11): Open-Meteo saatlik sıcaklık tahmini, bellekte önbellekli.

Open-Meteo ücretsizdir ve API anahtarı istemez. İstekte yalnızca kampüsün
konumu (`.env`: `WEATHER_LATITUDE`, `WEATHER_LONGITUDE`) gider.

Tahmin `cache_minutes` boyunca bellekte tutulur; ön soğutma her karar turunda
sorsa da Open-Meteo'ya en fazla bu sıklıkla gidilir. Servise ulaşılamazsa son
alınan tahmin kullanılmaya devam eder; hiç tahmin yoksa sıcaklık "bilinmiyor"
(None) olur ve ön soğutma sıcaklık eki olmadan hesaplanır.
"""

import logging
import threading
from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any

import httpx2

from app.db import utcnow

logger = logging.getLogger("uvicorn.error")

OPEN_METEO_URL = "https://api.open-meteo.com/v1/forecast"


@dataclass(frozen=True)
class Forecast:
    hourly_c: dict[datetime, float]  # saat başı (UTC) → °C
    fetched_at: datetime

    def temperature_at(self, when: datetime) -> float | None:
        """`when` anının içinde bulunduğu saatin tahmini; tahmin aralığı dışındaysa None."""
        hour = when.astimezone(UTC).replace(minute=0, second=0, microsecond=0)
        return self.hourly_c.get(hour)


def parse_forecast(data: dict[str, Any], fetched_at: datetime) -> Forecast:
    """Open-Meteo yanıtını (`hourly=temperature_2m`, `timezone=UTC`) çözer."""
    hourly = data["hourly"]
    temps: dict[datetime, float] = {}
    for time_text, value in zip(hourly["time"], hourly["temperature_2m"], strict=True):
        if value is None:
            continue
        temps[datetime.fromisoformat(time_text).replace(tzinfo=UTC)] = float(value)
    if not temps:
        raise ValueError("tahminde sıcaklık yok")
    return Forecast(hourly_c=temps, fetched_at=fetched_at)


def fetch_open_meteo(latitude: float, longitude: float, timeout_sec: float = 5.0) -> dict[str, Any]:
    response = httpx2.get(
        OPEN_METEO_URL,
        params={
            "latitude": latitude,
            "longitude": longitude,
            "hourly": "temperature_2m",
            "timezone": "UTC",
            "past_days": 1,
            "forecast_days": 3,
        },
        timeout=timeout_sec,
    )
    response.raise_for_status()
    return response.json()


class WeatherService:
    """Önbellekli tahmin. Karar döngüsünün iş parçacığından güvenle çağrılır."""

    def __init__(
        self,
        latitude: float,
        longitude: float,
        cache_minutes: float = 30,
        retry_minutes: float = 2,
        fetch: Callable[[float, float], dict[str, Any]] = fetch_open_meteo,
        clock: Callable[[], datetime] = utcnow,
    ) -> None:
        self._latitude = latitude
        self._longitude = longitude
        self._cache_for = timedelta(minutes=cache_minutes)
        # Servis çökükken her turda istek atılmasın.
        self._retry_after = timedelta(minutes=retry_minutes)
        self._fetch = fetch
        self._clock = clock
        self._forecast: Forecast | None = None
        self._last_attempt: datetime | None = None
        self._lock = threading.Lock()

    @property
    def cached(self) -> Forecast | None:
        return self._forecast

    def forecast(self) -> Forecast | None:
        with self._lock:
            now = self._clock()
            fresh = self._forecast is not None and now - self._forecast.fetched_at < self._cache_for
            recently_tried = self._last_attempt is not None and now - self._last_attempt < self._retry_after
            if fresh or recently_tried:
                return self._forecast
            self._last_attempt = now
            try:
                self._forecast = parse_forecast(self._fetch(self._latitude, self._longitude), now)
                logger.info("Hava durumu tahmini alındı (%d saat)", len(self._forecast.hourly_c))
            except Exception as error:  # ağ, HTTP ya da biçim hatası: eski tahminle devam
                logger.warning("Hava durumu alınamadı, %s: %s", "eski tahmin kullanılıyor" if self._forecast else "sıcaklık bilinmiyor", error)
            return self._forecast

    def temperature_at(self, when: datetime) -> float | None:
        forecast = self.forecast()
        return forecast.temperature_at(when) if forecast else None
