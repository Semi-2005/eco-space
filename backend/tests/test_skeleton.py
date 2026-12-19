from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy import inspect
from sqlalchemy.exc import IntegrityError, StatementError

from app.config import ROOT_DIR, Settings
from app.db import engine
from app.models import Device, OccupancyReading, Room, Schedule, Setting, Task


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "db": True, "mqtt": None}


def test_tables_created_on_startup(client):
    tables = set(inspect(engine).get_table_names())
    assert {"rooms", "devices", "occupancy_readings", "schedule", "settings", "tasks"} <= tables


def test_relative_sqlite_path_resolves_to_repo_root():
    settings = Settings(database_url="sqlite:///./data/ecospace.db")
    assert settings.resolved_database_url == f"sqlite:///{(ROOT_DIR / 'data/ecospace.db').as_posix()}"


def test_room_with_devices_and_readings(db):
    room = Room(id="B204", name="B204", capacity=40, has_iot=True)
    room.devices = [
        Device(kind="light", power_w=400),
        Device(kind="ac", power_w=2500, state={"on": True, "tier": 2, "target_c": 24}),
    ]
    db.add(room)
    db.add(OccupancyReading(room_id="B204", count=12, ts=datetime(2026, 12, 19, 9, 30, tzinfo=UTC)))
    db.commit()
    db.expunge_all()

    loaded = db.get(Room, "B204")
    assert {d.kind for d in loaded.devices} == {"light", "ac"}
    ac = next(d for d in loaded.devices if d.kind == "ac")
    assert ac.state == {"on": True, "tier": 2, "target_c": 24}


def test_times_stored_as_utc(db):
    db.add(Room(id="A101", name="A101", capacity=80))
    istanbul = timezone(timedelta(hours=3))
    db.add(OccupancyReading(room_id="A101", count=5, ts=datetime(2026, 12, 19, 12, 30, tzinfo=istanbul)))
    db.commit()
    db.expunge_all()

    reading = db.query(OccupancyReading).one()
    assert reading.ts == datetime(2026, 12, 19, 9, 30, tzinfo=UTC)
    assert reading.ts.tzinfo is UTC


def test_naive_datetime_rejected(db):
    db.add(Room(id="B205", name="B205", capacity=30))
    db.add(OccupancyReading(room_id="B205", count=1, ts=datetime(2026, 12, 19, 9, 30)))
    with pytest.raises(StatementError):
        db.commit()


def test_room_without_iot_and_task(db):
    db.add(Room(id="C302", name="C302", capacity=30, has_iot=False))
    db.add(Task(room_id="C302", message="C302 40 dk'dır boş, ışık ve klima açık, kapatın"))
    db.commit()
    task = db.query(Task).one()
    assert task.status == "open"
    assert task.created_at.tzinfo is UTC


def test_setting_holds_json(db):
    tiers = [{"max_pct": 30, "tier": 1, "target_c": 25}, {"max_pct": 100, "tier": 3, "target_c": 22}]
    db.add(Setting(key="ac_tiers", value=tiers, description="Doluluk yüzdesine göre klima kademeleri"))
    db.commit()
    db.expunge_all()
    assert db.get(Setting, "ac_tiers").value == tiers


@pytest.mark.parametrize(
    "bad",
    [
        lambda: Device(room_id="B204", kind="heater"),
        lambda: OccupancyReading(room_id="B204", count=-1, ts=datetime.now(UTC)),
        lambda: Schedule(
            room_id="B204",
            title="Fizik",
            starts_at=datetime(2026, 12, 19, 10, tzinfo=UTC),
            ends_at=datetime(2026, 12, 19, 9, tzinfo=UTC),
        ),
        lambda: Task(room_id="B204", message="x", status="maybe"),
        lambda: Device(room_id="YOK", kind="light"),
    ],
)
def test_constraints(db, bad):
    db.add(Room(id="B204", name="B204", capacity=40))
    db.commit()
    db.add(bad())
    with pytest.raises(IntegrityError):
        db.commit()
