"""Karar döngüsü ve cihaz durumu kaydı (MQTT sahte bir yayıncıyla değiştirilir)."""

from datetime import UTC, datetime, timedelta

from app.db import SessionLocal
from app.models import Device, OccupancyReading
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.control import Controller, record_device_state

NOW = datetime(2026, 12, 19, 10, 0, tzinfo=UTC)


def setup_room(db, light_on=True, empty_for=timedelta(minutes=11)):
    ensure_default_settings(db)  # light_off_after_min = 10, occupancy_stale_sec = 30
    seed_demo_rooms(db)
    db.query(Device).filter_by(room_id="B204", kind="light").one().state = {"on": light_on}
    # 11 dakika önce boşaldı, o zamandan beri 0 sayılıyor, son sayı 2 saniye önce.
    db.add(OccupancyReading(room_id="B204", count=5, ts=NOW - empty_for - timedelta(seconds=2)))
    db.add(OccupancyReading(room_id="B204", count=0, ts=NOW - empty_for))
    db.add(OccupancyReading(room_id="B204", count=0, ts=NOW - timedelta(seconds=2)))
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
