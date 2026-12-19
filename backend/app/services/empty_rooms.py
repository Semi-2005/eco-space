"""Boş sınıf listesi: Telegram sorgusu (K1-08) için.

Kural paneldeki boş sınıf bulucuyla aynıdır (frontend/src/pages/EmptyRooms.tsx);
biri değişirse diğeri de değişmeli: şu an dersi olmayan ve en az `need_min` dakika
ders başlamayacak sınıflardan sayısı 0 olanlar. İptal edilen ders yok sayılır,
kişi sayısı bilinmeyen sınıflar ayrı listelenir.
"""

import math
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Room, Schedule
from app.services.state import load_settings, room_occupancy
from app.services.wording import Say

ISTANBUL = timezone(timedelta(hours=3))  # Türkiye 2016'dan beri yaz saati uygulamıyor
LOOKAHEAD = timedelta(hours=24)


@dataclass(frozen=True)
class FreeRoom:
    name: str
    capacity: int
    next_starts_at: datetime | None  # önümüzdeki 24 saatte ders yoksa None
    free_min: float


def duration_text(minutes: float) -> str:
    """"2 sa 10 dk" gibi."""
    if 0 < minutes < 1:
        return "1 dk altı"
    hours, rest = divmod(int(minutes), 60)
    if hours == 0:
        return f"{rest} dk"
    return f"{hours} sa {rest} dk" if rest else f"{hours} sa"


def until_text(room: FreeRoom, now: datetime, say: Say) -> str:
    start = room.next_starts_at
    if start is None or start.astimezone(ISTANBUL).date() != now.astimezone(ISTANBUL).date():
        return say("bugün başka dersi yok", "bugün başka toplantısı yok")
    return f"sıradaki {say('ders', 'toplantı')} {start.astimezone(ISTANBUL):%H:%M}, {duration_text(room.free_min)} var"


def find_empty_rooms(db: Session, now: datetime, need_min: float) -> tuple[list[FreeRoom], list[FreeRoom]]:
    """(boş sınıflar, doluluğu bilinmeyenler); en uzun süre boş kalacak önce."""
    settings = load_settings(db)
    empty: list[FreeRoom] = []
    unknown: list[FreeRoom] = []
    for room in db.scalars(select(Room).order_by(Room.name)):
        starts_at = db.scalar(
            select(Schedule.starts_at)
            .where(
                Schedule.room_id == room.id,
                Schedule.cancelled.is_(False),
                Schedule.ends_at > now,
                Schedule.starts_at < now + LOOKAHEAD,
            )
            .order_by(Schedule.starts_at)
            .limit(1)
        )
        free_min = math.inf if starts_at is None else (starts_at - now).total_seconds() / 60
        if free_min <= 0 or free_min < need_min:
            continue
        count = room_occupancy(db, room.id, settings, now).count
        if count in (0, None):
            free = FreeRoom(room.name, room.capacity, starts_at, free_min)
            (empty if count == 0 else unknown).append(free)
    for rooms in (empty, unknown):
        rooms.sort(key=lambda r: -r.free_min)  # kararlı sıralama: eşitlerde ada göre kalır
    return empty, unknown
