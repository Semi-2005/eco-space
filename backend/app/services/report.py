"""Yöneticiye giden haftalık enerji raporu (K1-14).

Metni burada kurulur; Telegram botu gönderir, yönetim paneli önizler. Sayılar enerji
paneliyle aynı hesaptan gelir (`app.services.energy`). "En çok boş kalan sınıflar",
sınıf boşken ışığın ya da klimanın kapalı tutulduğu süreye göre sıralanır: sistem
olmasaydı cihazın boşuna açık kalacağı süre.
"""

from collections import Counter
from datetime import datetime, time, timedelta
from typing import Any

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Room, Task
from app.services.empty_rooms import duration_text
from app.services.energy import ISTANBUL, has_demo_records, savings
from app.services.wording import wording

REPORT_DAYS = 7
TOP_ROOMS = 3
# Saat gelince backend kapalıysa rapor, açıldıktan sonra bu süre içinde yine de gider.
LATE_LIMIT = timedelta(hours=24)

MONTHS = (
    "Ocak", "Şubat", "Mart", "Nisan", "Mayıs", "Haziran",
    "Temmuz", "Ağustos", "Eylül", "Ekim", "Kasım", "Aralık",
)  # fmt: skip


def report_period(now: datetime, include_today: bool) -> tuple[datetime, datetime]:
    """Elle istenen rapor bugünü de sayar (panelin "Son 7 gün" aralığı); otomatik
    rapor dünle biten yedi tam günü kapsar."""
    today = datetime.combine(now.astimezone(ISTANBUL).date(), time(0), tzinfo=ISTANBUL)
    if include_today:
        return today - timedelta(days=REPORT_DAYS - 1), now
    return today - timedelta(days=REPORT_DAYS), today


def last_due(settings: dict[str, Any], now: datetime) -> datetime | None:
    """Otomatik raporun en son gitmesi gereken an; rapor kapalıysa ya da çok geçtiyse None."""
    weekday = int(settings["report_weekday"])
    if weekday == 0:
        return None
    local = now.astimezone(ISTANBUL)
    midnight = datetime.combine(local.date(), time(0), tzinfo=ISTANBUL)
    due = midnight - timedelta(days=(local.isoweekday() - weekday) % 7) + timedelta(hours=int(settings["report_hour"]))
    if due > now:
        due -= timedelta(days=7)
    return due if now - due < LATE_LIMIT else None


def _number(value: float, digits: int) -> str:
    """Türkçe yazım: 1519.9 → "1.519,90"."""
    return f"{value:,.{digits}f}".translate(str.maketrans(",.", ".,"))


def _period_text(since: datetime, until: datetime) -> str:
    first = since.astimezone(ISTANBUL)
    last = (until - timedelta(microseconds=1)).astimezone(ISTANBUL)
    return f"{first.day} {MONTHS[first.month - 1]} – {last.day} {MONTHS[last.month - 1]}"


def _task_lines(db: Session, since: datetime, until: datetime) -> list[str]:
    rows = db.execute(
        select(Room.name, Task.status).join(Task.room).where(Task.created_at >= since, Task.created_at < until)
    ).all()
    total = Counter(name for name, _ in rows)
    done = Counter(name for name, status in rows if status == "done")
    return [
        f"{name}: {count} görev, " + ("hepsi yapıldı" if done[name] == count else f"{done[name]} tanesi yapıldı")
        for name, count in sorted(total.items(), key=lambda item: (-item[1], item[0]))
    ]


def report_text(db: Session, settings: dict[str, Any], since: datetime, until: datetime, now: datetime) -> str:
    rooms = savings(db, settings, since, until, now)
    kwh = sum(room.kwh for room in rooms)
    price, co2 = float(settings["energy_price_tl_per_kwh"]), float(settings["energy_co2_kg_per_kwh"])
    parts = [f"📊 EcoSpace haftalık rapor\n{_period_text(since, until)}"]

    if kwh > 0:
        parts.append(
            f"💰 {_number(kwh * price, 2)} TL tasarruf\n"
            f"⚡ {_number(kwh, 1)} kWh boşa harcanmadı\n"
            f"🌱 {_number(kwh * co2, 1)} kg CO₂ salımı önlendi"
        )
        # Işık ve klima aynı anda kapalıysa süre iki kez sayılmasın: uzun olanı al.
        empty = sorted(((max(room.hours.values()), room) for room in rooms), key=lambda item: -item[0])
        lines = [
            f"{place}. {room.name}: {duration_text(hours * 60)}, {_number(room.kwh, 1)} kWh"
            for place, (hours, room) in enumerate(empty[:TOP_ROOMS], start=1)
            if hours > 0
        ]
        title = wording(settings)("En çok boş kalan sınıflar", "En çok boş kalan odalar")
        parts.append(title + "\n" + "\n".join(lines))
    else:
        parts.append("Bu hafta sistemin kapattığı bir cihaz olmadı, tasarruf yok.")

    if tasks := _task_lines(db, since, until):
        parts.append("Görevliye giden görevler\n" + "\n".join(tasks))

    note = "Rakamlar cihaz gücünden hesaplanır, ölçüm değildir."
    if has_demo_records(db, since, until):
        note += " Kayıtların bir kısmı demo için üretilmiş örnek veridir."
    parts.append(note)
    return "\n\n".join(parts)
