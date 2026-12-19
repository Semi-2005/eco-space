"""Bir sınıfın anlık durumunu veritabanından çıkarır.

Hem `GET /api/rooms` hem de karar döngüsü bu fonksiyonları kullanır, böylece
panelin gösterdiği ile motorun karar verdiği durum aynı olur.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OccupancyReading, Room, Setting, Task


def load_settings(db: Session) -> dict[str, Any]:
    """Yönetici panelinden değiştirilen ayarları her seferinde veritabanından okur."""
    return {s.key: s.value for s in db.scalars(select(Setting))}


@dataclass(frozen=True)
class Occupancy:
    count: int | None  # bilinmiyorsa None
    count_ts: datetime | None  # son sayının zamanı (bayat olsa da)
    empty_since: datetime | None  # sınıf o andan beri kesintisiz boş; boş değilse None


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
        first_empty = select(OccupancyReading.ts).where(
            OccupancyReading.room_id == room_id, OccupancyReading.count == 0
        )
        if last_busy_ts is not None:
            first_empty = first_empty.where(OccupancyReading.ts > last_busy_ts)
        empty_since = db.scalars(first_empty.order_by(OccupancyReading.ts.asc()).limit(1)).first()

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
