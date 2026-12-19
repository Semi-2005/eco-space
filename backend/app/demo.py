"""Demo günü (K2-14): anlamlı bir günlük veri ve onu baştan kuran tek komut.

Kullanım (backend/ klasöründen; backend çalışırken de güvenli):
    python -m app.demo                     # demoyu başlangıç hâline getirir (okul)
    python -m app.demo --sahne             # sunum: sıfırlar ve örnek sayımları gönderir (Ctrl+C)
    python -m app.demo --ofis              # aynı gün, oda ve toplantı adlarıyla
    python -m app.demo --canli             # kamerasız sınıflara örnek sayım gönderir (Ctrl+C)
    python -m app.demo --canli C302=0      # istenen sınıf ve sayıyla

Sıfırlama sınıfları, ders programını, sayımları, görevleri ve enerji kayıtlarını
siler ve yeniden kurar. Dersler komutun çalıştığı ana göre yerleşir, yani demo
günün hangi saatinde olursa olsun aynı durumla başlar:

- B204: telefon kamerasıyla canlı sınıf; sıradaki dersi 3 saat sonra.
- B205: dersi sürüyor.
- A101: yarın 09:30'da sınav (ön soğutma planı).
- C302: IoT yok; dersi yeni bitti, 1 saat sonraki dersi iptal.

Son 30 günün enerji kayıtları ders programından üretilir (örnek veri, ölçüm değil)
ve `DEMO_REASON` ile işaretlenir; enerji paneli bunu yazar.
"""

import argparse
import logging
import random
import time as clock
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta

import paho.mqtt.publish as mqtt_publish
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.config import get_settings
from app.db import SessionLocal, init_db, utcnow
from app.models import AutoOff, Device, OccupancyReading, Room, Schedule, Setting, Task
from app.seed import DEMO_ROOMS, ensure_default_settings, seed_demo_rooms
from app.services.energy import DEMO_REASON, ISTANBUL
from app.services.mqtt_client import command_topic
from app.services.state import load_settings, room_occupancy
from app.services.venue_names import apply_venue_names
from app.services.wording import VENUE_KEY, Venue
from app.settings_catalog import SETTINGS_CATALOG

HISTORY_DAYS = 30  # ana ekrandaki "bu ay" ve "bu hafta" rakamları birbirinden farklı olsun
CLOSING = time(18)

# Sahnede dakikalarca beklenmesin diye kısa süreler; panelden değiştirilebilir.
# 15, 30 ve 45 saniye: ışık, klima ve görev sırayla gelsin, anlatan her birini gösterebilsin.
DEMO_SETTINGS = {"light_off_after_min": 0.25, "ac_off_after_min": 0.5, "task_after_min": 0.75}
# Takımın panelden girdiği gerçek değerler (birim fiyat, emisyon), uyarı süreleri ve rapor zamanı korunur.
KEPT_SETTINGS = ("energy_", "alert_", "report_")

SLOTS = [(time(8, 30), time(10, 20)), (time(10, 30), time(12, 20)), (time(13, 30), time(15, 20)), (time(15, 30), time(17, 20))]
# Sınıf → (ders saati, ders, beklenen kişi)
TIMETABLE = {
    "A101": [(0, "Fizik I", 64), (2, "Genel Kimya", 55)],
    "B204": [(0, "Veri Yapıları", 32), (2, "Algoritmalar", 27)],
    "B205": [(1, "Lineer Cebir", 24), (3, "İstatistik", 19)],
    "C302": [(1, "İngilizce", 22), (3, "Teknik Çizim", 16)],
}

DEFAULT_LIVE = {"B205": 26, "A101": 0}
FEED_INTERVAL_SEC = 5

# `--sahne`: telefonun saydığı sınıf ve onunla birlikte boşalan IoT'siz sınıf.
CAMERA_ROOM = "B204"
FOLLOWER_ROOM = "C302"
STAGE_LIVE = {**DEFAULT_LIVE, FOLLOWER_ROOM: 14}


@dataclass(frozen=True)
class DemoLesson:
    room_id: str
    title: str
    starts_at: datetime
    ends_at: datetime
    expected_count: int
    is_exam: bool = False
    cancelled: bool = False


def _at(day: date, at: time) -> datetime:
    return datetime.combine(day, at, tzinfo=ISTANBUL)


def _timetable(room_id: str, day: date) -> list[DemoLesson]:
    return [
        DemoLesson(room_id, title, _at(day, SLOTS[slot][0]), _at(day, SLOTS[slot][1]), expected)
        for slot, title, expected in TIMETABLE[room_id]
    ]


def _today_special(now: datetime) -> dict[str, list[DemoLesson]]:
    """Bugünün, komutun çalıştığı ana göre yerleşen dersleri."""
    base = now.replace(minute=now.minute // 5 * 5, second=0, microsecond=0)

    def lesson(room_id: str, title: str, start_min: int, expected: int, cancelled: bool = False) -> DemoLesson:
        start = base + timedelta(minutes=start_min)
        return DemoLesson(room_id, title, start, start + timedelta(minutes=110), expected, cancelled=cancelled)

    return {
        "A101": [],
        "B204": [lesson("B204", "Veri Yapıları", 180, 32)],
        "B205": [lesson("B205", "Lineer Cebir", -30, 26)],
        "C302": [lesson("C302", "İngilizce", -130, 22), lesson("C302", "Teknik Çizim", 60, 16, cancelled=True)],
    }


def build_lessons(now: datetime) -> list[DemoLesson]:
    """Son 30 günün hafta içi dersleri, bugün ve yarın (yarın A101'de sınav)."""
    now = now.astimezone(ISTANBUL)
    today, tomorrow = now.date(), now.date() + timedelta(days=1)
    special = _today_special(now)
    lessons: list[DemoLesson] = []
    for room_id in TIMETABLE:
        for back in range(HISTORY_DAYS, 0, -1):
            day = today - timedelta(days=back)
            if day.weekday() < 5:
                lessons += _timetable(room_id, day)
        # Bugün hafta sonuna denk gelse de demo günü dolu olsun: sabahtan beri biten dersler.
        first_special = min((item.starts_at for item in special[room_id]), default=now)
        lessons += [item for item in _timetable(room_id, today) if item.ends_at <= min(first_special, now)]
        lessons += special[room_id]
        if room_id == "A101":
            exam = DemoLesson("A101", "Fizik I Final", _at(tomorrow, time(9, 30)), _at(tomorrow, time(11, 20)), 72, is_exam=True)
            lessons += [exam, *(item for item in _timetable(room_id, tomorrow) if item.starts_at >= exam.ends_at)]
        else:
            lessons += _timetable(room_id, tomorrow)
    return lessons


def build_auto_offs(lessons: list[DemoLesson], now: datetime) -> list[AutoOff]:
    """Biten her dersten sonra sistemin yapacağı kapatmalar. Cihaz sıradaki derste (klima
    ön soğutmayla biraz önce) yeniden açılır; günün son dersinden sonra 18:00'e kadar kapalı kalır.

    Kayıtların hepsi kapanmış yazılır: açık kalsa canlı demodaki ilk kapatma sayılmazdı.
    """
    iot = {room["id"] for room in DEMO_ROOMS if room["has_iot"]}
    events = []
    for lesson in lessons:
        if lesson.room_id not in iot or lesson.cancelled or lesson.ends_at >= now:
            continue
        day = lesson.ends_at.astimezone(ISTANBUL).date()
        following = [
            other.starts_at
            for other in lessons
            if other.room_id == lesson.room_id and not other.cancelled and other.starts_at >= lesson.ends_at
        ]
        for kind, wait_min, lead_min in (("light", 10, 0), ("ac", 15, 20)):
            off = lesson.ends_at + timedelta(minutes=wait_min)
            on_again = min([_at(day, CLOSING), now, *(start - timedelta(minutes=lead_min) for start in following)])
            if off < on_again:
                events.append(
                    AutoOff(
                        room_id=lesson.room_id,
                        kind=kind,
                        commanded_at=off,
                        confirmed_at=off,
                        on_again_at=on_again,
                        reason=DEMO_REASON,
                    )
                )
    return events


def build_tasks(lessons: list[DemoLesson], now: datetime, first_id: int) -> list[Task]:
    """IoT'siz sınıfın geçmiş görevleri; hepsi yapılmış."""
    tasks = []
    for lesson in lessons:
        created = lesson.ends_at + timedelta(minutes=15)
        done = created + timedelta(minutes=6)
        if lesson.room_id == "C302" and not lesson.cancelled and done <= now:
            tasks.append(
                Task(
                    # Numaralar kaldığı yerden sürer: çalışan Telegram botu görevleri numarasıyla
                    # izler, silinen görevin numarası yeniden kullanılırsa yenisini eskisi sanır.
                    id=first_id + len(tasks),
                    room_id="C302",
                    message="C302 15 dakikadır boş. Işık ve klima açıksa kapatın.",
                    status="done",
                    created_at=created,
                    done_at=done,
                )
            )
    return tasks


def reset_demo(db: Session, now: datetime, venue: Venue = "school") -> dict[str, int]:
    """Demoyu başlangıç hâline getirir; eklenen kayıt sayılarını döndürür."""
    ensure_default_settings(db)
    seed_demo_rooms(db)
    next_task_id = (db.scalar(select(func.max(Task.id))) or 0) + 1

    for model in (OccupancyReading, Schedule, AutoOff, Task):
        db.execute(delete(model))
    db.execute(delete(Room).where(Room.id.not_in([spec["id"] for spec in DEMO_ROOMS])))

    # Sınıflar silinip yeniden eklenmez: cihazların bildirdiği son durum kaybolursa
    # çalışan backend onu simülatör yeniden yayınlayana kadar bilemezdi.
    for spec in DEMO_ROOMS:
        room = db.get_one(Room, spec["id"])
        room.name, room.capacity, room.has_iot = spec["id"], spec["capacity"], spec["has_iot"]
        for device in db.scalars(select(Device).where(Device.room_id == room.id)):
            device.power_w = spec["light_w"] if device.kind == "light" else spec["ac_w"]

    for key, setting_spec in SETTINGS_CATALOG.items():
        if not key.startswith(KEPT_SETTINGS):
            db.get_one(Setting, key).value = DEMO_SETTINGS.get(key, setting_spec.default)
    db.get_one(Setting, VENUE_KEY).value = venue

    lessons = build_lessons(now)
    auto_offs = build_auto_offs(lessons, now)
    tasks = build_tasks(lessons, now, next_task_id)
    db.add_all([Schedule(**vars(lesson)) for lesson in lessons])
    db.add_all([*auto_offs, *tasks])
    db.flush()
    apply_venue_names(db, venue)
    db.commit()
    return {"ders": len(lessons), "enerji kaydı": len(auto_offs), "görev": len(tasks)}


def turn_on_devices(host: str, port: int) -> bool:
    """IoT'li sınıfların ışığını ve klimasını açar; broker'a ulaşılamazsa False."""
    payloads = {"light": '{"on": true}', "ac": '{"on": true, "tier": 2, "target_c": 24}'}
    messages = [
        {"topic": command_topic(spec["id"], kind), "payload": payload, "qos": 1, "retain": False}
        for spec in DEMO_ROOMS
        if spec["has_iot"]
        for kind, payload in payloads.items()
    ]
    try:
        mqtt_publish.multiple(messages, hostname=host, port=port)
    except OSError:
        return False
    return True


def feed_counts(db: Session, counts: dict[str, int], now: datetime) -> None:
    """Her sınıfa bir örnek sayım yazar; dolu sınıfta sayı gerçekteki gibi bir iki kişi oynar."""
    for room_id, count in counts.items():
        value = max(1, count + random.choice((-1, 0, 0, 1))) if count else 0
        db.add(OccupancyReading(room_id=room_id, count=value, ts=now))
    db.commit()


def _room_count(text: str) -> tuple[str, int]:
    room_id, _, count = text.partition("=")
    if not room_id or not count.isdecimal():
        raise argparse.ArgumentTypeError(f"'{text}' anlaşılmadı, örnek: B205=26")
    return room_id, int(count)


class Stage:
    """Sahne sayımları: kameralı sınıf boşalınca C302 de boşalır, böylece görev için ayrıca
    komut çalıştırmak gerekmez. Kamera birini görene kadar beklenir; yeniden dolunca başa döner."""

    def __init__(self) -> None:
        self._was_busy = False
        self.emptied = False

    def counts(self, camera: int | None) -> dict[str, int]:
        if camera:
            self._was_busy, self.emptied = True, False
        elif camera == 0 and self._was_busy:
            self.emptied = True
        return {**STAGE_LIVE, FOLLOWER_ROOM: 0} if self.emptied else STAGE_LIVE


def _run_stage() -> None:
    stage, sent, sent_at = Stage(), None, 0.0
    print(f"Sahne hazır. {CAMERA_ROOM} telefonla sayılır; boşalınca {FOLLOWER_ROOM} de boşalır. Durdurmak için Ctrl+C.", flush=True)
    try:
        while True:
            with SessionLocal() as db:
                counts = stage.counts(room_occupancy(db, CAMERA_ROOM, load_settings(db), utcnow()).count)
                if counts != sent or clock.monotonic() - sent_at >= FEED_INTERVAL_SEC:
                    if sent is not None and counts != sent:
                        print(f"{datetime.now():%H:%M:%S} {CAMERA_ROOM} {'boşaldı' if stage.emptied else 'yeniden doldu'}.", flush=True)
                    feed_counts(db, counts, utcnow())
                    sent, sent_at = counts, clock.monotonic()
            clock.sleep(1)
    except KeyboardInterrupt:
        print("\nDurduruldu; sayılar birazdan 'bilinmiyor' olur.")


def _run_feed(counts: dict[str, int]) -> None:
    with SessionLocal() as db:
        unknown = set(counts) - set(db.scalars(select(Room.id)))
    if unknown:
        raise SystemExit(f"Sınıf kayıtlı değil: {', '.join(sorted(unknown))}")
    print(f"Örnek sayım gönderiliyor: {', '.join(f'{k}={v}' for k, v in counts.items())}. Durdurmak için Ctrl+C.")
    try:
        while True:
            with SessionLocal() as db:
                feed_counts(db, counts, utcnow())
            clock.sleep(FEED_INTERVAL_SEC)
    except KeyboardInterrupt:
        print("\nDurduruldu; sayılar birazdan 'bilinmiyor' olur.")


def main(argv: Sequence[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="smartclass demo günü")
    parser.add_argument(
        "--canli",
        nargs="*",
        type=_room_count,
        metavar="SINIF=SAYI",
        help="sıfırlamaz; kamerasız sınıflara 5 saniyede bir örnek sayım gönderir (varsayılan: B205=26 A101=0)",
    )
    parser.add_argument("--ofis", action="store_true", help="demoyu ofis diliyle ve toplantılarla kurar (varsayılan: okul)")
    parser.add_argument(
        "--sahne", action="store_true", help=f"sıfırlar, sonra örnek sayımları gönderir; {CAMERA_ROOM} boşalınca {FOLLOWER_ROOM} de boşalır"
    )
    args = parser.parse_args(argv)

    init_db()
    if args.canli is not None:
        _run_feed(dict(args.canli) or DEFAULT_LIVE)
        return

    with SessionLocal() as db:
        added = reset_demo(db, utcnow(), "office" if args.ofis else "school")
    print(f"Demo sıfırlandı ({'ofis' if args.ofis else 'okul'}): {', '.join(f'{count} {name}' for name, count in added.items())}.")
    print("Bekleme süreleri: ışık 15 sn, klima 30 sn, görevli görevi 45 sn.")
    # paho, komutlar onaylanıp bağlantı düzgün kapandıktan sonra da "not connected" hatası yazıyor.
    logging.getLogger("paho.mqtt.client").setLevel(logging.CRITICAL)
    settings = get_settings()
    if turn_on_devices(settings.mqtt_host, settings.mqtt_port):
        print("Işık ve klimalara 'aç' komutu gönderildi.")
    else:
        print("Uyarı: MQTT broker'a ulaşılamadı, cihazlar açılmadı. Broker'ı ve simülatörü başlatıp yeniden deneyin.")
    if args.sahne:
        _run_stage()


if __name__ == "__main__":
    main()
