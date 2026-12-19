"""Kullanım yeri (okul/ofis): yalnızca metinler değişir."""

from datetime import UTC, datetime, timedelta

import pytest

from app import demo
from app.db import utcnow
from app.models import AutoOff, Schedule, Setting
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.report import report_period, report_text
from app.services.state import load_settings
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
