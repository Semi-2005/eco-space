"""Ön soğutma: karar döngüsü ve `/api/precool` (K2-12)."""

from datetime import timedelta

from app.db import SessionLocal, utcnow
from app.models import Device, Schedule, Setting
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.control import Controller


def add_lesson(db, room_id="A101", starts_in=timedelta(minutes=20), **fields):
    now = utcnow()
    item = Schedule(
        room_id=room_id,
        title=fields.pop("title", "Final"),
        starts_at=now + starts_in,
        ends_at=now + starts_in + timedelta(hours=2),
        expected_count=fields.pop("expected_count", 60),
        **fields,
    )
    db.add(item)
    db.commit()
    return now


def test_controller_precools_with_forecast(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    db.query(Device).filter_by(room_id="A101", kind="ac").one().state = {"on": False, "tier": 1, "target_c": 25}
    now = add_lesson(db)  # 80 kişilik sınıfa 60 kişi (%75)
    asked = []

    def forecast(when):
        asked.append(when)
        return 31.0

    publish = []
    Controller(lambda a: publish.append(a) or True, forecast=forecast).tick(now)
    assert [(a.room_id, a.payload) for a in publish] == [("A101", {"on": True, "tier": 3, "target_c": 23.0})]
    assert asked and abs((asked[0] - (now + timedelta(minutes=20))).total_seconds()) < 1  # dersin başladığı saat


def test_cancelled_lesson_gets_no_precool(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    now = add_lesson(db, cancelled=True)
    assert Controller(lambda a: True, forecast=lambda when: 31.0).tick(now) == []


def test_manual_override_temperature_wins(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    db.get(Setting, "weather_override_c").value = 36
    db.commit()
    now = add_lesson(db, starts_in=timedelta(minutes=44))  # 36 °C: 10 + 30 + 7.5 → 45 dk
    sent = Controller(lambda a: True, forecast=lambda when: 5.0).tick(now)
    assert [a.room_id for a in sent] == ["A101"]
    assert "dışarısı 36 °C" in sent[0].reason


def test_precool_api(client):
    with SessionLocal() as db:
        seed_demo_rooms(db)
        add_lesson(db, starts_in=timedelta(minutes=20), title="Final", is_exam=True)
        add_lesson(db, room_id="B205", starts_in=timedelta(hours=3), title="Fizik", expected_count=10)
        add_lesson(db, room_id="C302", starts_in=timedelta(minutes=5), title="IoT yok")
        db.get(Setting, "weather_override_c").value = 30
        db.commit()

    plans = client.get("/api/precool").json()
    assert [p["room_id"] for p in plans] == ["A101", "B205"]  # derse göre sıralı, IoT'siz sınıf yok
    final = plans[0]
    # 30 °C: 10 + 15 + 7.5 = 32.5; sınav ×1.5 = 48.75
    assert final["minutes"] == 48.8
    assert (final["temp_extra_min"], final["occupancy_extra_min"], final["exam_multiplier"]) == (15, 7.5, 1.5)
    assert (final["mode"], final["outside_c"], final["outside_source"]) == ("soğutma", 30, "elle")
    assert final["active"] is True
    assert plans[1]["active"] is False
    assert final["precool_starts_at"].endswith("Z")


def test_precool_api_without_weather(client):
    with SessionLocal() as db:
        seed_demo_rooms(db)
        add_lesson(db)
    [plan] = client.get("/api/precool").json()
    assert (plan["outside_c"], plan["outside_source"], plan["mode"]) == (None, "yok", "yok")
