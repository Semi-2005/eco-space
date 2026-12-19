"""Demo verisi: sınıflar, cihazlar, varsayılan ayarlar.

Kullanım (backend/ klasöründen):
    python -m app.seed           # eksik olanları ekler, var olana dokunmaz
    python -m app.seed --reset   # sınıfları ve sayımları silip baştan yükler

Varsayılan ayarlar uygulama her açıldığında da eklenir (yalnızca eksik olanlar);
yönetici panelinden değiştirilmiş bir değerin üzerine yazılmaz.
"""

import argparse
from typing import Any

from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.db import SessionLocal, init_db
from app.models import Device, Room, Setting

# Karar motorunda sabit eşik yok; bunlar yalnızca ilk değerler.
DEFAULT_SETTINGS: dict[str, tuple[Any, str]] = {
    "light_off_after_min": (10, "Sınıf bu kadar dakika kesintisiz boş kalırsa ışık kapatılır"),
    "occupancy_stale_sec": (30, "Bu kadar saniyedir sayı gelmiyorsa kişi sayısı 'bilinmiyor' sayılır"),
}

# docs/contracts.md "Demo sınıfları". Güçler yer tutucudur, yönetici panelinden değiştirilecek.
DEMO_ROOMS: list[dict[str, Any]] = [
    {"id": "B204", "capacity": 40, "has_iot": True, "light_w": 400, "ac_w": 2500},
    {"id": "B205", "capacity": 30, "has_iot": True, "light_w": 300, "ac_w": 2000},
    {"id": "A101", "capacity": 80, "has_iot": True, "light_w": 800, "ac_w": 5000},
    {"id": "C302", "capacity": 30, "has_iot": False, "light_w": 300, "ac_w": 2000},
]


def ensure_default_settings(db: Session) -> list[str]:
    existing = set(db.scalars(select(Setting.key)))
    added = []
    for key, (value, description) in DEFAULT_SETTINGS.items():
        if key not in existing:
            db.add(Setting(key=key, value=value, description=description))
            added.append(key)
    db.commit()
    return added


def seed_demo_rooms(db: Session, reset: bool = False) -> list[str]:
    if reset:
        # Sayımlar, program ve görevler veritabanındaki ON DELETE CASCADE ile gider.
        db.execute(delete(Room))
        db.commit()
    existing = set(db.scalars(select(Room.id)))
    added = []
    for spec in DEMO_ROOMS:
        if spec["id"] in existing:
            continue
        # IoT'siz sınıfta da cihaz kaydı tutulur: enerji hesabı gücünü kullanır,
        # ama komut MQTT yerine görevliye görev olarak gider.
        room = Room(id=spec["id"], name=spec["id"], capacity=spec["capacity"], has_iot=spec["has_iot"])
        room.devices = [Device(kind="light", power_w=spec["light_w"]), Device(kind="ac", power_w=spec["ac_w"])]
        db.add(room)
        added.append(spec["id"])
    db.commit()
    return added


def main() -> None:
    parser = argparse.ArgumentParser(description="smartclass demo verisi")
    parser.add_argument("--reset", action="store_true", help="sınıfları ve sayımları silip baştan yükle")
    args = parser.parse_args()

    init_db()
    with SessionLocal() as db:
        settings = ensure_default_settings(db)
        rooms = seed_demo_rooms(db, reset=args.reset)
    print(f"Eklenen ayarlar: {', '.join(settings) or '-'}")
    print(f"Eklenen sınıflar: {', '.join(rooms) or '-'}")


if __name__ == "__main__":
    main()
