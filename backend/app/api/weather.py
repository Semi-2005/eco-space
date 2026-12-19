"""Panelin köşesindeki hava durumu (K1-20)."""

from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session

from app.db import get_db, utcnow
from app.schemas import WeatherOut
from app.services.state import load_settings, outside_temperature

router = APIRouter(prefix="/api/weather", tags=["weather"])


@router.get("", response_model=WeatherOut)
def current_weather(request: Request, db: Session = Depends(get_db)) -> WeatherOut:
    """Şu anki dış sıcaklık (klimanın kullandığı değerin aynısı) ve gökyüzü."""
    now = utcnow()
    weather = getattr(request.app.state, "weather", None)
    outside_c, source = outside_temperature(load_settings(db), weather.temperature_at if weather else None, now)
    # Sıcaklık elle girildiyse gerçek gökyüzü onunla uyuşmaz (35 °C ve kar gibi), gösterilmez.
    sky = weather.sky_at(now) if weather and source == "tahmin" else None
    return WeatherOut(
        outside_c=outside_c,
        outside_source=source,
        condition=sky.condition if sky else None,
        is_day=sky.is_day if sky else None,
    )
