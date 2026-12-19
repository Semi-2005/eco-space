"""`POST /api/occupancy` ve `GET /api/rooms` (docs/contracts.md, 2 ve 4)."""

from datetime import timedelta

from app.db import SessionLocal, utcnow
from app.models import Device, OccupancyReading, Setting
from app.seed import seed_demo_rooms


def seed():
    with SessionLocal() as db:
        seed_demo_rooms(db)


def iso(dt):
    return dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def test_post_occupancy_stores_reading(client):
    seed()
    ts = utcnow().replace(microsecond=0)
    response = client.post("/api/occupancy", json={"room_id": "B204", "count": 12, "ts": iso(ts)})
    assert response.status_code == 204
    assert response.content == b""
    with SessionLocal() as db:
        reading = db.query(OccupancyReading).one()
    assert (reading.room_id, reading.count, reading.ts) == ("B204", 12, ts)


def test_post_occupancy_unknown_room_is_404(client):
    seed()
    response = client.post("/api/occupancy", json={"room_id": "Z999", "count": 1, "ts": iso(utcnow())})
    assert response.status_code == 404


def test_post_occupancy_rejects_bad_input(client):
    seed()
    bad = [
        {"room_id": "B204", "count": -1, "ts": iso(utcnow())},
        {"room_id": "B204", "count": 1, "ts": "2026-12-19T09:30:00"},  # saat dilimi yok
        {"room_id": "B204", "count": 1},
    ]
    for body in bad:
        assert client.post("/api/occupancy", json=body).status_code == 422, body


def test_list_rooms_matches_contract(client):
    seed()
    ts = utcnow().replace(microsecond=0) - timedelta(seconds=2)
    client.post("/api/occupancy", json={"room_id": "B204", "count": 12, "ts": iso(ts)})
    with SessionLocal() as db:
        ac = db.query(Device).filter_by(room_id="B204", kind="ac").one()
        ac.state = {"on": True, "tier": 2, "target_c": 24}
        light = db.query(Device).filter_by(room_id="B204", kind="light").one()
        light.state = {"on": True}
        db.commit()

    response = client.get("/api/rooms")
    assert response.status_code == 200
    rooms = {room["id"]: room for room in response.json()}
    assert list(rooms) == ["A101", "B204", "B205", "C302"]
    assert rooms["B204"] == {
        "id": "B204",
        "name": "B204",
        "capacity": 40,
        "has_iot": True,
        "count": 12,
        "count_ts": iso(ts),
        "light": {"on": True},
        "ac": {"on": True, "tier": 2, "target_c": 24},
        "ac_mode": None,  # dış sıcaklık bilinmiyor
    }
    # Sayı ve cihaz durumu henüz gelmedi.
    assert rooms["B205"]["count"] is None and rooms["B205"]["light"] is None
    # IoT'siz sınıfta cihaz durumu yok.
    assert rooms["C302"]["has_iot"] is False and rooms["C302"]["light"] is None and rooms["C302"]["ac"] is None


def test_ac_mode_follows_outside_temperature(client):
    seed()
    with SessionLocal() as db:
        db.query(Device).filter_by(room_id="B204", kind="ac").one().state = {"on": True, "tier": 2, "target_c": 24}
        db.query(Device).filter_by(room_id="A101", kind="ac").one().state = {"on": False, "tier": 1, "target_c": 25}
        db.commit()
    for outside, expected in ((35, "soğutma"), (5, "ısıtma")):
        with SessionLocal() as db:
            db.get(Setting, "weather_override_c").value = outside
            db.commit()
        modes = {room["id"]: room["ac_mode"] for room in client.get("/api/rooms").json()}
        assert modes == {"A101": None, "B204": expected, "B205": None, "C302": None}  # kapalı klimanın yönü yok


def test_stale_count_shows_null(client):
    seed()
    with SessionLocal() as db:
        db.get(Setting, "occupancy_stale_sec").value = 30
        db.commit()
    old = utcnow().replace(microsecond=0) - timedelta(seconds=60)
    client.post("/api/occupancy", json={"room_id": "B204", "count": 5, "ts": iso(old)})
    room = next(r for r in client.get("/api/rooms").json() if r["id"] == "B204")
    assert room["count"] is None
    assert room["count_ts"] == iso(old)


class FakeBridge:
    def __init__(self, connected=True):
        self.connected = connected
        self.sent = []

    def publish_command(self, room_id, kind, payload):
        if self.connected:
            self.sent.append((room_id, kind, payload))
        return self.connected


def test_switch_light_sends_command(client):
    seed()
    client.app.state.mqtt = bridge = FakeBridge()
    assert client.post("/api/rooms/B204/light", json={"on": True}).status_code == 202
    assert client.post("/api/rooms/B204/light", json={"on": False}).status_code == 202
    assert bridge.sent == [("B204", "light", {"on": True}), ("B204", "light", {"on": False})]


def test_switch_light_errors(client):
    seed()
    client.app.state.mqtt = bridge = FakeBridge()
    assert client.post("/api/rooms/Z999/light", json={"on": True}).status_code == 404
    assert client.post("/api/rooms/C302/light", json={"on": True}).status_code == 409  # IoT yok
    assert client.post("/api/rooms/B204/light", json={}).status_code == 422
    assert bridge.sent == []
    client.app.state.mqtt = FakeBridge(connected=False)
    assert client.post("/api/rooms/B204/light", json={"on": True}).status_code == 503
    client.app.state.mqtt = None
    assert client.post("/api/rooms/B204/light", json={"on": True}).status_code == 503
