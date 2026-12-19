"""Yönetici panelinden sınıf ve cihaz yönetimi (K3-05)."""

import pytest

from app.db import SessionLocal
from app.models import OccupancyReading, Schedule
from app.seed import seed_demo_rooms


@pytest.fixture
def seeded(admin):
    with SessionLocal() as db:
        seed_demo_rooms(db)
    return admin


def test_create_room_with_devices(seeded):
    response = seeded.post("/api/rooms", json={"id": "D101", "capacity": 25, "has_iot": False, "light_w": 250, "ac_w": 1800})
    assert response.status_code == 201
    assert response.json() == {"id": "D101", "name": "D101", "capacity": 25, "has_iot": False}
    devices = seeded.get("/api/devices", params={"room_id": "D101"}).json()
    assert [(d["kind"], d["power_w"], d["state"]) for d in devices] == [("ac", 1800, None), ("light", 250, None)]
    assert "D101" in [r["id"] for r in seeded.get("/api/rooms").json()]


@pytest.mark.parametrize(
    "body",
    [
        {"id": "B2/04", "capacity": 10},  # MQTT konusunu bozar
        {"id": "B#", "capacity": 10},
        {"id": "", "capacity": 10},
        {"id": "D101", "capacity": 0},
        {"id": "D101", "capacity": 10, "ac_w": -1},
    ],
)
def test_invalid_room_rejected(seeded, body):
    assert seeded.post("/api/rooms", json=body).status_code == 422


def test_duplicate_room(seeded):
    assert seeded.post("/api/rooms", json={"id": "B204", "capacity": 10}).status_code == 409


def test_update_room(seeded):
    response = seeded.patch("/api/rooms/C302", json={"capacity": 35, "has_iot": True, "name": "C302 Lab"})
    assert response.json() == {"id": "C302", "name": "C302 Lab", "capacity": 35, "has_iot": True}
    assert seeded.patch("/api/rooms/C302", json={"capacity": None}).status_code == 422
    assert seeded.patch("/api/rooms/Z999", json={"capacity": 5}).status_code == 404


def test_delete_room_removes_its_data(seeded):
    from datetime import UTC, datetime, timedelta

    with SessionLocal() as db:
        now = datetime.now(UTC)
        db.add(OccupancyReading(room_id="B205", count=3, ts=now))
        db.add(Schedule(room_id="B205", title="Fizik", starts_at=now, ends_at=now + timedelta(hours=1)))
        db.commit()
    assert seeded.delete("/api/rooms/B205").status_code == 204
    assert seeded.delete("/api/rooms/B205").status_code == 404
    with SessionLocal() as db:
        assert db.query(OccupancyReading).filter_by(room_id="B205").count() == 0
        assert db.query(Schedule).filter_by(room_id="B205").count() == 0
    assert seeded.get("/api/devices", params={"room_id": "B205"}).json() == []


def test_update_device_power(seeded):
    device = seeded.get("/api/devices", params={"room_id": "B204"}).json()[0]
    response = seeded.patch(f"/api/devices/{device['id']}", json={"power_w": 3100})
    assert response.status_code == 200
    assert response.json()["power_w"] == 3100
    assert seeded.patch(f"/api/devices/{device['id']}", json={"power_w": -5}).status_code == 422
    assert seeded.patch("/api/devices/999", json={"power_w": 5}).status_code == 404
