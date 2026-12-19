"""Enerji tasarrufu (K2-13): önlenen açık kalma süresi × cihaz gücü → kWh, TL, CO₂.

Varsayım (panelde açıkça gösterilir): sistem olmasaydı boş sınıfta açık kalan
cihaz, biri yeniden açana kadar ya da en geç `energy_baseline_off_hour`
saatinde (İstanbul; bina kapanırken görevli her şeyi kapatır) kapanırdı.
Önlenen süre, karar motorunun kapattığı cihazın kapandığını bildirdiği andan
(`AutoOff.confirmed_at`) başlar ve şunların ilkinde biter:
cihaz yeniden açıldı (`on_again_at`), o günün kapanış saati, şimdi.

TL ve CO₂ için birim fiyat ve şebeke emisyon faktörü ayarlardan gelir; güç,
cihaz kaydındaki değerdir (yönetici panelinden değiştirilir). Elle kapatılan
cihazlar ve IoT'si olmayan sınıflardaki görevler hesaba katılmaz.
"""

from dataclasses import dataclass, field
from datetime import datetime, time, timedelta, timezone
from typing import Any

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models import AutoOff, Device, Room

ISTANBUL = timezone(timedelta(hours=3))  # Türkiye'de yaz saati yok

# `app.demo` ile üretilen geçmiş kayıtların nedeni; panel bunların gerçek ölçüm olmadığını yazar.
DEMO_REASON = "demo verisi"


def baseline_end(off_at: datetime, baseline_off_hour: int) -> datetime:
    """Sistem olmasaydı cihazın en geç kapanacağı an: kapatıldığı günün kapanış saati (İstanbul)."""
    local = off_at.astimezone(ISTANBUL)
    day_start = datetime.combine(local.date(), time(0), tzinfo=ISTANBUL)
    return day_start + timedelta(hours=baseline_off_hour)


def prevented_interval(
    confirmed_at: datetime, on_again_at: datetime | None, now: datetime, baseline_off_hour: int
) -> tuple[datetime, datetime] | None:
    end = min(t for t in (on_again_at, now, baseline_end(confirmed_at, baseline_off_hour)) if t is not None)
    return (confirmed_at, end) if end > confirmed_at else None


def overlap_hours(interval: tuple[datetime, datetime], since: datetime, until: datetime) -> float:
    start, end = max(interval[0], since), min(interval[1], until)
    return max(0.0, (end - start).total_seconds() / 3600)


@dataclass
class RoomSaving:
    room_id: str
    name: str
    hours: dict[str, float] = field(default_factory=lambda: {"light": 0.0, "ac": 0.0})
    kwh: float = 0.0


def savings(db: Session, settings: dict[str, Any], since: datetime, until: datetime, now: datetime) -> list[RoomSaving]:
    """`since`–`until` aralığına düşen önlenen süre ve kWh, sınıf başına (her sınıf listede)."""
    hour = int(settings["energy_baseline_off_hour"])
    rooms = {room.id: RoomSaving(room.id, room.name) for room in db.scalars(select(Room).order_by(Room.id))}
    power = {(d.room_id, d.kind): d.power_w for d in db.scalars(select(Device))}
    events = db.scalars(
        select(AutoOff).where(
            AutoOff.confirmed_at.is_not(None),
            AutoOff.confirmed_at < until,
            or_(AutoOff.on_again_at.is_(None), AutoOff.on_again_at > since),
        )
    )
    for event in events:
        assert event.confirmed_at is not None
        interval = prevented_interval(event.confirmed_at, event.on_again_at, now, hour)
        if interval is None or event.room_id not in rooms:
            continue
        hours = overlap_hours(interval, since, until)
        saving = rooms[event.room_id]
        saving.hours[event.kind] += hours
        saving.kwh += hours * power.get((event.room_id, event.kind), 0.0) / 1000
    return list(rooms.values())


def has_demo_records(db: Session, since: datetime, until: datetime) -> bool:
    """Aralıkta demo için üretilmiş (gerçekte yaşanmamış) kapatma kaydı var mı."""
    query = select(AutoOff.id).where(
        AutoOff.reason == DEMO_REASON, AutoOff.confirmed_at < until, AutoOff.on_again_at > since
    )
    return db.scalars(query.limit(1)).first() is not None
