"""Bir sınıfın anlık durumunu veritabanından çıkarır.

Hem `GET /api/rooms` hem de karar döngüsü bu fonksiyonları kullanır, böylece
panelin gösterdiği ile motorun karar verdiği durum aynı olur.
"""

from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.models import OccupancyReading, Room, Schedule, Setting, Task


def load_settings(db: Session) -> dict[str, Any]:
    """Yönetici panelinden değiştirilen ayarları her seferinde veritabanından okur."""
    return {s.key: s.value for s in db.scalars(select(Setting))}


@dataclass(frozen=True)
class Occupancy:
    count: int | None  # bilinmiyorsa None
    count_ts: datetime | None  # son sayının zamanı (bayat olsa da)
    empty_since: datetime | None  # sınıf o andan beri kesintisiz boş; boş değilse None


def _unbroken_empty_since(
    db: Session, room_id: str, last_busy_ts: datetime | None, stale_after: timedelta
) -> datetime | None:
    """Son dolu sayımdan beri gelen boş sayımların, arası kopmamış son dizisinin başı.

    İki sayım arası `stale_after` süresini aşıyorsa kamera o arada kapalıydı ve sınıfın boş
    olduğu bilinmiyor; o süre boş sayılmaz, bekleme yeniden başlar.
    """
    empties = select(
        OccupancyReading.ts, func.lag(OccupancyReading.ts).over(order_by=OccupancyReading.ts).label("previous")
    ).where(OccupancyReading.room_id == room_id, OccupancyReading.count == 0)
    if last_busy_ts is not None:
        empties = empties.where(OccupancyReading.ts > last_busy_ts)
    reading = empties.subquery()
    # julianday SQLite'a özgüdür; PostgreSQL'e geçilirse iki zamanın farkı doğrudan alınabilir.
    gap_sec = (func.julianday(reading.c.ts) - func.julianday(reading.c.previous)) * 86400
    return db.scalar(
        select(func.max(reading.c.ts)).where(
            or_(reading.c.previous.is_(None), gap_sec > stale_after.total_seconds())
        )
    )


def room_occupancy(db: Session, room_id: str, settings: dict[str, Any], now: datetime) -> Occupancy:
    last = db.scalars(
        select(OccupancyReading)
        .where(OccupancyReading.room_id == room_id)
        .order_by(OccupancyReading.ts.desc())
        .limit(1)
    ).first()
    if last is None:
        return Occupancy(count=None, count_ts=None, empty_since=None)

    # Kare gelmiyorsa sayı uydurulmaz: süre aşıldıysa "bilinmiyor" (docs/contracts.md, 2).
    stale_after = timedelta(seconds=float(settings["occupancy_stale_sec"]))
    if now - last.ts > stale_after:
        return Occupancy(count=None, count_ts=last.ts, empty_since=None)

    empty_since = None
    if last.count == 0:
        last_busy_ts = db.scalars(
            select(OccupancyReading.ts)
            .where(OccupancyReading.room_id == room_id, OccupancyReading.count > 0)
            .order_by(OccupancyReading.ts.desc())
            .limit(1)
        ).first()
        empty_since = _unbroken_empty_since(db, room_id, last_busy_ts, stale_after)

    return Occupancy(count=last.count, count_ts=last.ts, empty_since=empty_since)


def device_states(room: Room) -> dict[str, dict[str, Any] | None]:
    """Cihazların bildirdiği son durum; IoT'siz sınıfta hepsi None."""
    states: dict[str, dict[str, Any] | None] = {"light": None, "ac": None}
    if room.has_iot:
        for device in room.devices:
            states[device.kind] = device.state
    return states


def device_on_since(room: Room) -> dict[str, datetime | None]:
    """Cihazların en son açıldığı an; IoT'siz sınıfta ya da bilinmiyorsa None."""
    since: dict[str, datetime | None] = {"light": None, "ac": None}
    if room.has_iot:
        for device in room.devices:
            since[device.kind] = device.on_since
    return since


@dataclass(frozen=True)
class TaskStatus:
    has_open: bool
    last_created_at: datetime | None


def task_status(db: Session, room_id: str) -> TaskStatus:
    has_open = db.scalars(select(Task.id).where(Task.room_id == room_id, Task.status == "open").limit(1)).first()
    last = db.scalars(
        select(Task.created_at).where(Task.room_id == room_id).order_by(Task.created_at.desc()).limit(1)
    ).first()
    return TaskStatus(has_open=has_open is not None, last_created_at=last)


def current_or_next_lesson(db: Session, room_id: str, now: datetime) -> Schedule | None:
    """Sınıfın şu an süren ya da sıradaki, iptal edilmemiş dersi (iptal edilen ders için sınıf hazırlanmaz)."""
    return db.scalars(
        select(Schedule)
        .where(Schedule.room_id == room_id, Schedule.cancelled.is_(False), Schedule.ends_at > now)
        .order_by(Schedule.starts_at, Schedule.id)
        .limit(1)
    ).first()


def outside_temperature(
    settings: dict[str, Any], forecast: Callable[[datetime], float | None] | None, when: datetime
) -> tuple[float | None, str]:
    """Dış sıcaklık ve kaynağı: "elle" (demo ayarı), "tahmin" (Open-Meteo) ya da "yok"."""
    override = settings.get("weather_override_c")
    if override is not None:
        return float(override), "elle"
    value = forecast(when) if forecast is not None else None
    return value, "tahmin" if value is not None else "yok"
