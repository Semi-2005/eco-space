from app.models import Device, OccupancyReading, Room, Setting
from app.seed import DEMO_ROOMS, ensure_default_settings, seed_demo_rooms


def test_seed_is_idempotent(db):
    assert seed_demo_rooms(db) == [r["id"] for r in DEMO_ROOMS]
    assert seed_demo_rooms(db) == []
    assert db.query(Room).count() == 4
    assert db.query(Device).count() == 8
    assert db.get(Room, "C302").has_iot is False


def test_default_settings_do_not_overwrite_admin_changes(db):
    ensure_default_settings(db)
    db.get(Setting, "light_off_after_min").value = 0.5
    db.commit()
    assert ensure_default_settings(db) == []
    assert db.get(Setting, "light_off_after_min").value == 0.5


def test_reset_removes_rooms_and_their_readings(db):
    seed_demo_rooms(db)
    from datetime import UTC, datetime

    db.add(OccupancyReading(room_id="B204", count=3, ts=datetime.now(UTC)))
    db.get(Room, "B204").capacity = 99
    db.commit()
    seed_demo_rooms(db, reset=True)
    db.expire_all()
    assert db.get(Room, "B204").capacity == 40
    assert db.query(OccupancyReading).count() == 0
