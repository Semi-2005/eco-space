"""Kullanım yeri (okul/ofis): metinler, oda ve ders adları değişir."""

from datetime import UTC, datetime, timedelta

import pytest

from app import demo
from app.db import utcnow
from app.models import AutoOff, Room, Schedule, Setting, Task
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.report import report_period, report_text
from app.services.state import load_settings
from app.services.venue_names import OFFICE_ROOMS, OFFICE_TITLES
from tests.test_telegram_bot import FakeTelegram, ask

SCHOOL_WORDS = ("sınıf", "ders", "sınav")


@pytest.fixture
def office(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    db.get(Setting, "venue_type").value = "office"
    db.commit()
    return db


def test_varsayilan_okul_panelden_degisir(client, admin):
    assert client.get("/api/venue").json() == {"venue": "school"}
    assert admin.patch("/api/settings", json={"venue_type": "hastane"}).status_code == 422
    assert admin.patch("/api/settings", json={"venue_type": "office"}).status_code == 200
    assert client.get("/api/venue").json() == {"venue": "office"}


def test_ofiste_ayar_ve_enerji_metinlerinde_okul_kelimesi_yok(client, office):
    descriptions = {s["key"]: s["description"] for s in client.get("/api/settings").json() if s["key"] != "venue_type"}
    text = " ".join([*descriptions.values(), client.get("/api/energy").json()["assumptions"]["text"]]).lower()
    assert not [word for word in SCHOOL_WORDS if word in text]
    assert "oda bu kadar dakika" in text


@pytest.mark.parametrize("text", ["/start", "/bos", "merhaba"])
def test_ofiste_bot_oda_der(office, text):
    (reply,) = ask(FakeTelegram(), text)
    assert "oda" in reply.lower() and not [word for word in SCHOOL_WORDS if word in reply.lower()]


def test_ofiste_rapor_oda_der(office):
    start = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    office.add(
        AutoOff(room_id="B204", kind="light", commanded_at=start, confirmed_at=start, on_again_at=start + timedelta(hours=2))
    )
    office.commit()
    now = datetime(2026, 12, 18, 12, 0, tzinfo=UTC)
    text = report_text(office, load_settings(office), *report_period(now, True), now)
    assert "En çok boş kalan odalar" in text and "sınıf" not in text


def test_ofis_demosu_ayni_gunu_toplantilarla_kurar(db):
    now = utcnow()
    school = demo.reset_demo(db, now)
    school_titles = {lesson.title for lesson in db.query(Schedule)}
    assert demo.reset_demo(db, now, "office") == school
    db.expire_all()
    assert db.get(Setting, "venue_type").value == "office"
    assert not school_titles & {lesson.title for lesson in db.query(Schedule)}
    demo.reset_demo(db, now)  # düz komut okula döndürür
    db.expire_all()
    assert db.get(Setting, "venue_type").value == "school"


def _names(db):
    db.expire_all()
    return (
        {room.id: room.name for room in db.query(Room)},
        sorted((lesson.id, lesson.title) for lesson in db.query(Schedule)),
        sorted((task.id, task.message) for task in db.query(Task)),
    )


def test_gecis_oda_ve_toplanti_adlarini_cevirir_okula_donunce_geri_gelir(client, admin, db):
    demo.reset_demo(db, utcnow())
    before = _names(db)

    assert admin.patch("/api/settings", json={"venue_type": "office"}).status_code == 200
    rooms, lessons, tasks = _names(db)
    assert rooms == OFFICE_ROOMS
    assert {title for _, title in lessons} <= set(OFFICE_TITLES.values())
    assert all(message.startswith("Eğitim Odası 15 dakikadır boş.") for _, message in tasks)
    assert {plan["room_name"] for plan in client.get("/api/precool").json()} <= set(OFFICE_ROOMS.values())

    admin.patch("/api/settings", json={"venue_type": "school"})
    assert _names(db) == before


def test_gecis_elle_verilen_adlara_dokunmaz(admin, db):
    demo.reset_demo(db, utcnow())
    db.get(Room, "B205").name = "Fizik Laboratuvarı"
    db.query(Schedule).filter_by(title="Algoritmalar").update({"title": "Satranç Kulübü"})
    db.commit()
    admin.patch("/api/settings", json={"venue_type": "office"})
    rooms, lessons, _ = _names(db)
    assert rooms["B205"] == "Fizik Laboratuvarı" and rooms["B204"] == "Toplantı Salonu"
    assert "Satranç Kulübü" in {title for _, title in lessons}


def test_ofiste_eklenen_oda_adsizsa_oda_adi_alir(admin, office):
    admin.post("/api/rooms", json={"id": "D10", "capacity": 8})
    assert _names(office)[0]["D10"] == "Oda D10"
    admin.patch("/api/settings", json={"venue_type": "school"})
    assert _names(office)[0]["D10"] == "D10"


def test_her_dersin_farkli_bir_toplanti_adi_var():
    titles = {title for lessons in demo.TIMETABLE.values() for _, title, _ in lessons} | {"Fizik I Final"}
    assert titles == set(OFFICE_TITLES)
    assert len(set(OFFICE_TITLES.values())) == len(OFFICE_TITLES)
