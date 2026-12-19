"""Enerji tasarrufu (K2-13): kapatma kaydı, önlenen süre, kWh/TL/CO₂ ve API."""

from datetime import UTC, datetime, timedelta

from app.db import SessionLocal, utcnow
from app.models import AutoOff, Device, Setting
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.control import Controller, record_device_state
from app.services.energy import baseline_end, prevented_interval

# İstanbul 10:00
T0 = datetime(2026, 12, 19, 7, 0, tzinfo=UTC)


def test_baseline_end_is_closing_hour_in_istanbul():
    assert baseline_end(T0, 18) == datetime(2026, 12, 19, 15, 0, tzinfo=UTC)
    assert baseline_end(T0, 24) == datetime(2026, 12, 19, 21, 0, tzinfo=UTC)


def test_prevented_interval_ends_at_first_of_on_again_now_closing():
    later = T0 + timedelta(hours=20)
    assert prevented_interval(T0, T0 + timedelta(hours=2), later, 18) == (T0, T0 + timedelta(hours=2))
    assert prevented_interval(T0, None, T0 + timedelta(hours=1), 18) == (T0, T0 + timedelta(hours=1))
    assert prevented_interval(T0, None, later, 18) == (T0, datetime(2026, 12, 19, 15, 0, tzinfo=UTC))
    evening = datetime(2026, 12, 19, 16, 0, tzinfo=UTC)  # İstanbul 19:00: zaten kapanmış olurdu
    assert prevented_interval(evening, None, later, 18) is None


def test_controller_records_auto_off_and_device_reports_close_it(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    from tests.helpers import empty_readings

    now = utcnow()
    db.query(Device).filter_by(room_id="B204", kind="light").one().state = {"on": True}
    db.add_all(empty_readings("B204", now - timedelta(minutes=11), now - timedelta(seconds=1)))
    db.commit()

    controller = Controller(lambda action: True)
    assert [a.device for a in controller.tick(now)] == ["light"]
    controller.tick(now + timedelta(seconds=40))  # tekrar gönderilse de ikinci kayıt açılmaz
    events = db.query(AutoOff).all()
    assert [(e.room_id, e.kind, e.confirmed_at, e.on_again_at) for e in events] == [("B204", "light", None, None)]
    assert events[0].reason == "10 dakikadır boş"

    record_device_state("B204", "light", {"on": False})
    db.expire_all()
    assert db.query(AutoOff).one().confirmed_at is not None
    record_device_state("B204", "light", {"on": True})  # biri ışığı yeniden açtı
    db.expire_all()
    assert db.query(AutoOff).one().on_again_at is not None


def test_manual_off_is_not_counted(db):
    seed_demo_rooms(db)
    record_device_state("B204", "light", {"on": True})
    record_device_state("B204", "light", {"on": False})
    assert db.query(AutoOff).count() == 0


def add_event(room_id, kind, confirmed_at, on_again_at=None):
    with SessionLocal() as db:
        db.add(AutoOff(room_id=room_id, kind=kind, commanded_at=confirmed_at, confirmed_at=confirmed_at, on_again_at=on_again_at))
        db.commit()


def yesterday_afternoon():
    """Dün 15:00 (İstanbul). Olaylar kapanış saatinden önceye düşsün, test günün her saatinde geçsin."""
    return (utcnow() - timedelta(days=1)).replace(hour=12, minute=0, second=0, microsecond=0)


def test_energy_api(client):
    with SessionLocal() as db:
        seed_demo_rooms(db)  # B204: ışık 400 W, klima 2500 W
    now = yesterday_afternoon()
    start = now - timedelta(hours=2)
    add_event("B204", "light", start, start + timedelta(hours=1))  # 1 saat, 0.4 kWh
    add_event("B204", "ac", start + timedelta(minutes=30), start + timedelta(minutes=54))  # 0.4 saat, 1 kWh
    add_event("B205", "light", start + timedelta(hours=1), start + timedelta(hours=1, minutes=30))  # 0.5 saat × 300 W
    with SessionLocal() as db:
        db.add(AutoOff(room_id="A101", kind="ac", commanded_at=start))  # cihaz hiç kapanmadı: sayılmaz
        db.commit()

    body = client.get("/api/energy", params={"from": (now - timedelta(hours=3)).isoformat()}).json()
    rooms = {r["room_id"]: r for r in body["rooms"]}
    assert set(rooms) == {"A101", "B204", "B205", "C302"}
    assert (rooms["B204"]["light_hours"], rooms["B204"]["ac_hours"], rooms["B204"]["kwh"]) == (1.0, 0.4, 1.4)
    assert rooms["B204"]["tl"] == 4.2  # 1.4 × 3 TL
    assert rooms["B204"]["co2_kg"] == 0.616  # 1.4 × 0.44
    assert rooms["A101"]["kwh"] == 0
    assert body["total"]["kwh"] == 1.55
    assert body["assumptions"]["price_tl_per_kwh"] == 3.0
    assert "18:00" in body["assumptions"]["text"]
    assert body["from"].endswith("Z") and body["to"].endswith("Z")


def test_energy_api_clips_to_period_and_uses_settings(client):
    with SessionLocal() as db:
        seed_demo_rooms(db)
        db.get(Setting, "energy_price_tl_per_kwh").value = 5
        db.commit()
    now = yesterday_afternoon()
    add_event("B204", "light", now - timedelta(hours=4), now - timedelta(hours=2))
    body = client.get("/api/energy", params={"from": (now - timedelta(hours=3)).isoformat()}).json()
    b204 = next(r for r in body["rooms"] if r["room_id"] == "B204")
    assert b204["light_hours"] == 1.0  # 2 saatin yalnızca son 1 saati aralıkta
    assert b204["tl"] == 2.0  # 0.4 kWh × 5 TL


def test_energy_api_rejects_bad_period(client):
    now = utcnow()
    assert client.get("/api/energy", params={"from": now.isoformat(), "to": (now - timedelta(hours=1)).isoformat()}).status_code == 422
    assert client.get("/api/energy").status_code == 200  # varsayılan: bugün


def test_device_reply_racing_the_record_is_still_counted(db):
    """Simülatör "kapandım" bildirimini, komut yayınlanır yayınlanmaz gönderebilir."""
    ensure_default_settings(db)
    seed_demo_rooms(db)
    from tests.helpers import empty_readings

    now = utcnow()
    db.query(Device).filter_by(room_id="B204", kind="light").one().state = {"on": True}
    db.add_all(empty_readings("B204", now - timedelta(minutes=11), now - timedelta(seconds=1)))
    db.commit()

    def publish_and_reply_at_once(action):
        record_device_state(action.room_id, action.device, action.payload)
        return True

    Controller(publish_and_reply_at_once).tick(now)
    db.expire_all()
    assert db.query(AutoOff).one().confirmed_at is not None


def test_failed_publish_leaves_no_record(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    from tests.helpers import empty_readings

    now = utcnow()
    db.query(Device).filter_by(room_id="B204", kind="light").one().state = {"on": True}
    db.add_all(empty_readings("B204", now - timedelta(minutes=11), now - timedelta(seconds=1)))
    db.commit()
    assert Controller(lambda action: False).tick(now) == []
    assert db.query(AutoOff).count() == 0
