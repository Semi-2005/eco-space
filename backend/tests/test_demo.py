"""Demo günü (K2-14): günün her saatinde tutarlı veri, çalışan sistemi bozmayan sıfırlama."""

from datetime import UTC, datetime, timedelta

import pytest

from app import demo
from app.db import utcnow
from app.models import AutoOff, Device, OccupancyReading, Room, Schedule, Setting, Task
from app.services.energy import ISTANBUL, savings
from app.services.state import current_or_next_lesson, load_settings

TIMES = [
    datetime(2026, 12, 19, hour, minute, tzinfo=ISTANBUL)  # cumartesi
    for hour, minute in [(0, 7), (6, 0), (9, 42), (12, 31), (15, 25), (17, 58), (23, 55)]
] + [datetime(2026, 12, 21, 11, 3, tzinfo=ISTANBUL)]  # pazartesi


@pytest.mark.parametrize("now", TIMES, ids=lambda t: t.strftime("%a-%H%M"))
def test_lessons_fit_the_moment_of_reset(db, now):
    demo.reset_demo(db, now.astimezone(UTC))

    running = current_or_next_lesson(db, "B205", now)
    assert running.starts_at <= now < running.ends_at
    assert current_or_next_lesson(db, "B204", now).starts_at > now + timedelta(hours=2)
    exam = current_or_next_lesson(db, "A101", now)
    assert exam.is_exam and exam.starts_at.astimezone(ISTANBUL).date() == now.date() + timedelta(days=1)
    assert db.query(Schedule).filter_by(room_id="C302", cancelled=True).one().starts_at > now

    for room_id in demo.TIMETABLE:
        planned = db.query(Schedule).filter_by(room_id=room_id, cancelled=False).order_by(Schedule.starts_at).all()
        assert all(a.ends_at <= b.starts_at for a, b in zip(planned, planned[1:])), room_id


@pytest.mark.parametrize("now", TIMES, ids=lambda t: t.strftime("%a-%H%M"))
def test_generated_energy_records_are_closed_and_in_the_past(db, now):
    demo.reset_demo(db, now.astimezone(UTC))
    events = db.query(AutoOff).all()
    assert events
    assert all(e.confirmed_at < e.on_again_at <= now for e in events)
    assert all(e.on_again_at.astimezone(ISTANBUL).hour <= 18 for e in events)
    week = {s.room_id: s.kwh for s in savings(db, load_settings(db), now - timedelta(days=8), now, now)}
    assert all(week[room_id] > 0 for room_id in ("A101", "B204", "B205"))
    assert week["C302"] == 0  # IoT'siz sınıf hesaba katılmaz


def test_reset_restores_the_demo_but_keeps_what_the_team_and_devices_reported(db):
    now = utcnow()
    demo.reset_demo(db, now)
    first = {model: db.query(model).count() for model in (Room, Device, Schedule, AutoOff, Task)}
    last_task_id = max(task.id for task in db.query(Task))

    # Prova sırasında değişenler
    db.add(Room(id="D101", name="D101", capacity=10))
    db.add(OccupancyReading(room_id="B204", count=3, ts=now))
    db.add(Task(room_id="C302", message="açık görev"))
    db.get(Room, "B204").capacity = 99
    db.get(Setting, "weather_override_c").value = 35
    db.get(Setting, "light_off_after_min").value = 7
    db.get(Setting, "energy_price_tl_per_kwh").value = 4.25
    db.query(Device).filter_by(room_id="B204", kind="light").one().state = {"on": False}
    db.commit()

    demo.reset_demo(db, now)
    db.expire_all()
    assert {model: db.query(model).count() for model in first} == first
    assert db.get(Room, "B204").capacity == 40
    assert db.query(OccupancyReading).count() == 0
    assert db.get(Setting, "weather_override_c").value is None
    assert db.get(Setting, "light_off_after_min").value == 0.25
    assert db.get(Setting, "energy_price_tl_per_kwh").value == 4.25
    assert db.query(Device).filter_by(room_id="B204", kind="light").one().state == {"on": False}
    # Bot görevleri numarasıyla izler: silinen görevlerin (açık olan dahil) numarası yeniden kullanılmaz.
    assert min(task.id for task in db.query(Task)) > last_task_id + 1
    assert db.query(Task).filter_by(status="open").count() == 0


def test_energy_panel_says_when_records_are_generated(client, db):
    before = client.get("/api/energy").json()
    assert "demo için üretilmiş" not in before["assumptions"]["text"] and before["has_demo_data"] is False
    demo.reset_demo(db, utcnow())
    since = (utcnow() - timedelta(days=7)).strftime("%Y-%m-%dT%H:%M:%SZ")
    after = client.get("/api/energy", params={"from": since}).json()
    assert "demo için üretilmiş" in after["assumptions"]["text"] and after["has_demo_data"] is True


def test_live_counts_show_on_the_panel(client, db):
    demo.reset_demo(db, utcnow())
    demo.feed_counts(db, {"B205": 26, "A101": 0}, utcnow())
    counts = {room["id"]: room["count"] for room in client.get("/api/rooms").json()}
    assert counts["A101"] == 0 and 25 <= counts["B205"] <= 27
    assert counts["B204"] is None


def test_devices_are_turned_on_only_where_there_is_iot(monkeypatch):
    sent = []
    monkeypatch.setattr(demo.mqtt_publish, "multiple", lambda messages, **kwargs: sent.extend(messages))
    assert demo.turn_on_devices("localhost", 1883) is True
    assert len(sent) == 6
    assert not any("C302" in message["topic"] or message["retain"] for message in sent)

    def refuse(*args, **kwargs):
        raise ConnectionRefusedError

    monkeypatch.setattr(demo.mqtt_publish, "multiple", refuse)
    assert demo.turn_on_devices("localhost", 1883) is False


@pytest.mark.parametrize("bad", ["B205", "B205=", "=3", "B205=-1", "B205=çok"])
def test_live_argument_errors(bad):
    with pytest.raises(SystemExit):
        demo.main(["--canli", bad])


def test_stage_empties_the_room_without_iot_together_with_the_camera_room():
    stage = demo.Stage()
    c302 = [stage.counts(camera)["C302"] for camera in (None, 0, 2, None, 0, None, 0, 3, 0)]
    # Kamera birini görmeden önceki sıfır sayılmaz; kamera susunca durum korunur; yeniden dolunca başa döner.
    assert c302 == [14, 14, 14, 14, 0, 0, 0, 14, 0]
    assert "B204" not in stage.counts(2)  # telefonun saydığı sınıfa örnek sayım karışmaz


def test_stage_waits_are_in_the_order_they_are_told():
    waits = demo.DEMO_SETTINGS
    assert waits["light_off_after_min"] < waits["ac_off_after_min"] < waits["task_after_min"]
