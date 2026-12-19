"""Enerji paneli API'si (K2-13): önlenen açık kalma süresi, kWh, TL, CO₂."""

from datetime import datetime, time

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import AwareDatetime
from sqlalchemy.orm import Session

from app.db import get_db, utcnow
from app.schemas import EnergyAssumptions, EnergyOut, EnergyTotals, RoomEnergy
from app.services.energy import ISTANBUL, has_demo_records, savings
from app.services.state import load_settings
from app.services.wording import wording

router = APIRouter(prefix="/api/energy", tags=["energy"])


def _totals(light_hours: float, ac_hours: float, kwh: float, price: float, co2: float) -> dict[str, float]:
    return {
        "light_hours": round(light_hours, 3),
        "ac_hours": round(ac_hours, 3),
        "kwh": round(kwh, 3),
        "tl": round(kwh * price, 2),
        "co2_kg": round(kwh * co2, 3),
    }


def _decimal(value: float) -> str:
    """Panelde gösterilen metin için Türkçe ondalık: 0.44 → "0,44"."""
    return f"{value:g}".replace(".", ",")


@router.get("", response_model=EnergyOut)
def energy(
    from_: AwareDatetime | None = Query(default=None, alias="from", description="Varsayılan: bugün 00:00 (İstanbul)"),
    to: AwareDatetime | None = Query(default=None, description="Varsayılan: şimdi"),
    db: Session = Depends(get_db),
) -> EnergyOut:
    """Aralıkta sistemin önlediği açık kalma süresi ve karşılığı, sınıf başına ve toplam."""
    now = utcnow()
    until = min(to or now, now)
    since = from_ or datetime.combine(now.astimezone(ISTANBUL).date(), time(0), tzinfo=ISTANBUL)
    if since >= until:
        raise HTTPException(422, "'from', 'to'dan önce olmalı")

    settings = load_settings(db)
    price = float(settings["energy_price_tl_per_kwh"])
    co2 = float(settings["energy_co2_kg_per_kwh"])
    hour = int(settings["energy_baseline_off_hour"])

    rooms = [
        RoomEnergy(room_id=r.room_id, name=r.name, **_totals(r.hours["light"], r.hours["ac"], r.kwh, price, co2))
        for r in savings(db, settings, since, until, now)
    ]
    total = EnergyTotals(
        **_totals(
            sum(r.light_hours for r in rooms), sum(r.ac_hours for r in rooms), sum(r.kwh for r in rooms), price, co2
        )
    )
    say = wording(settings)
    text = (
        f"Sistem boş {say('sınıfta', 'odada')} bir cihazı kapattığında, o cihazın biri yeniden açana kadar, en geç de saat "
        f"{hour:02d}:00 (İstanbul) olana kadar açık kalacağı varsayılır. kWh = önlenen süre × cihaz gücü; "
        f"TL = kWh × {_decimal(price)} TL/kWh; CO₂ = kWh × {_decimal(co2)} kg/kWh. "
        f"Elle kapatmalar ve IoT'siz {say('sınıflar', 'odalar')} dahil değil."
    )
    demo = has_demo_records(db, since, until)
    if demo:
        text += " Bu aralıktaki kayıtların bir kısmı demo için üretilmiş örnek veridir, gerçek ölçüm değildir."
    return EnergyOut(
        from_=since,
        to=until,
        assumptions=EnergyAssumptions(price_tl_per_kwh=price, co2_kg_per_kwh=co2, baseline_off_hour=hour, text=text),
        total=total,
        rooms=rooms,
        has_demo_data=demo,
    )
