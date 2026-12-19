"""Karar döngüsü ve cihaz durumu kaydı (MQTT sahte bir yayıncıyla değiştirilir)."""

from datetime import UTC, datetime, timedelta

from app.db import SessionLocal
from app.models import Device, OccupancyReading
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.control import Controller, record_device_state
from tests.helpers import empty_readings

NOW = datetime(2026, 12, 19, 10, 0, tzinfo=UTC)


def setup_room(db, light_on=True, empty_for=timedelta(minutes=11)):
    ensure_default_settings(db)  # light_off_after_min = 10, occupancy_stale_sec = 30
    seed_demo_rooms(db)
    db.query(Device).filter_by(room_id="B204", kind="light").one().state = {"on": light_on}
    # 11 dakika önce boşaldı, o zamandan beri 0 sayılıyor, son sayı 2 saniye önce.
    db.add(OccupancyReading(room_id="B204", count=5, ts=NOW - empty_for - timedelta(seconds=2)))
    db.add_all(empty_readings("B204", NOW - empty_for, NOW - timedelta(seconds=2)))
    db.commit()


class FakePublisher:
    def __init__(self, ok=True):
        self.ok = ok
        self.sent = []

    def __call__(self, action):
        self.sent.append(action)
        return self.ok


def test_tick_turns_off_light_of_empty_room(db):
    setup_room(db)
    publish = FakePublisher()
    sent = Controller(publish).tick(NOW)
    assert [(a.room_id, a.device, a.payload) for a in sent] == [("B204", "light", {"on": False})]
    assert publish.sent == sent


def test_tick_does_nothing_before_wait(db):
    setup_room(db, empty_for=timedelta(minutes=5))
    assert Controller(FakePublisher()).tick(NOW) == []


def test_camera_returning_after_a_gap_does_not_turn_off_at_once(db):
    """K1-09: kamera 2 saat kapalı kaldı, dönünce boş görüyor. O arada ne olduğu bilinmediği için bekleme baştan başlar."""
    setup_room(db, empty_for=timedelta(hours=3))
    db.query(OccupancyReading).filter(
        OccupancyReading.ts > NOW - timedelta(hours=2), OccupancyReading.ts < NOW - timedelta(seconds=5)
    ).delete()
    db.commit()
    assert Controller(FakePublisher()).tick(NOW) == []


def test_same_command_not_resent_until_timeout(db):
    setup_room(db)
    publish = FakePublisher()
    # Turlar, son sayının bayatlık sınırı (30 sn) içinde kalacak kadar yakın.
    controller = Controller(publish, resend_after=timedelta(seconds=10))
    controller.tick(NOW)
    controller.tick(NOW + timedelta(seconds=5))  # cihaz henüz cevap vermedi
    assert len(publish.sent) == 1
    controller.tick(NOW + timedelta(seconds=11))
    assert len(publish.sent) == 2


def test_failed_publish_is_retried_next_tick(db):
    setup_room(db)
    publish = FakePublisher(ok=False)
    controller = Controller(publish)
    assert controller.tick(NOW) == []
    publish.ok = True
    assert len(controller.tick(NOW + timedelta(seconds=5))) == 1


def test_record_device_state_updates_device(db):
    seed_demo_rooms(db)
    assert record_device_state("B204", "ac", {"on": True, "tier": 3, "target_c": 22})
    db.expire_all()
    device = db.query(Device).filter_by(room_id="B204", kind="ac").one()
    assert device.state == {"on": True, "tier": 3, "target_c": 22}
    assert device.state_ts is not None


def test_record_device_state_ignores_unknown_or_invalid(db):
    seed_demo_rooms(db)
    assert not record_device_state("Z999", "light", {"on": True})
    assert not record_device_state("B204", "light", {"on": "evet"})
    assert not record_device_state("B204", "heater", {"on": True})
    db.expire_all()
    assert db.query(Device).filter_by(room_id="B204", kind="light").one().state is None


def test_record_device_state_tracks_when_device_turned_on(db):
    seed_demo_rooms(db)
    light = lambda: db.query(Device).filter_by(room_id="B204", kind="light").one()  # noqa: E731
    record_device_state("B204", "light", {"on": True})
    db.expire_all()
    first_on = light().on_since
    assert first_on is not None
    record_device_state("B204", "light", {"on": True})  # simülatör aynı durumu yeniden yayınladı
    db.expire_all()
    assert light().on_since == first_on
    record_device_state("B204", "light", {"on": False})
    db.expire_all()
    assert light().on_since is None


def test_light_switched_on_in_long_empty_room_is_not_turned_off_at_once(db):
    """Kişi 1'in kapı 8 notu, karar döngüsüyle birlikte."""
    setup_room(db, empty_for=timedelta(hours=2))
    db.query(Device).filter_by(room_id="B204", kind="light").one().on_since = NOW - timedelta(seconds=5)
    db.commit()
    assert Controller(FakePublisher()).tick(NOW) == []


def test_tick_sets_ac_tier_from_occupancy(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    db.query(Device).filter_by(room_id="B205", kind="ac").one().state = {"on": True, "tier": 1, "target_c": 25}
    db.add(OccupancyReading(room_id="B205", count=24, ts=NOW - timedelta(seconds=2)))  # 30 kişilik sınıfta %80
    db.commit()
    publish = FakePublisher()
    Controller(publish).tick(NOW)
    assert [(a.room_id, a.device, a.payload) for a in publish.sent] == [
        ("B205", "ac", {"on": True, "tier": 3, "target_c": 23.0})
    ]


def _init_db_on(engine):
    import app.db as db_module

    original = db_module.engine
    db_module.engine = engine
    try:
        db_module.init_db()
    finally:
        db_module.engine = original


def test_init_db_adds_new_columns_to_old_database(tmp_path):
    """K2-06 öncesi `data/ecospace.db` dosyasında `devices.on_since` yoktu."""
    from sqlalchemy import create_engine, inspect, text

    from app.db import Base

    old = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    Base.metadata.create_all(old)
    with old.begin() as connection:
        connection.execute(text("ALTER TABLE devices DROP COLUMN on_since"))
    _init_db_on(old)
    _init_db_on(old)  # ikinci açılışta bir şey değişmez
    assert "on_since" in {column["name"] for column in inspect(old).get_columns("devices")}


def test_init_db_refuses_to_guess_required_columns(tmp_path):
    import pytest
    from sqlalchemy import create_engine, text

    old = create_engine(f"sqlite:///{tmp_path / 'old.db'}")
    with old.begin() as connection:
        connection.execute(text("CREATE TABLE devices (id INTEGER PRIMARY KEY, room_id VARCHAR(16), kind VARCHAR(8))"))
    with pytest.raises(RuntimeError, match="power_w"):
        _init_db_on(old)


def test_command_resent_when_device_reports_new_state(db):
    """Kapatılan ışık elle yeniden açılırsa 30 sn beklemeden yeniden kapatılabilir."""
    setup_room(db)
    publish = FakePublisher()
    controller = Controller(publish, resend_after=timedelta(seconds=30))
    controller.tick(NOW)
    light = db.query(Device).filter_by(room_id="B204", kind="light").one()
    light.state_ts = NOW + timedelta(seconds=1)  # cihaz yeni durum bildirdi (hâlâ açık)
    db.commit()
    controller.tick(NOW + timedelta(seconds=5))
    assert len(publish.sent) == 2
