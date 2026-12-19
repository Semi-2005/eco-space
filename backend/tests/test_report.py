"""Haftalık rapor testleri (K1-14)."""

import asyncio
from datetime import UTC, datetime, timedelta

import pytest

from app.db import SessionLocal, utcnow
from app.models import AutoOff, Setting, Task
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.report import last_due, report_period, report_text
from app.services.state import load_settings
from app.services.telegram_bot import TelegramError
from tests.test_telegram_bot import ADMIN, FakeTelegram, ask, make_bot, message

# Pazartesi 21 Aralık 2026, İstanbul 09:05
MONDAY = datetime(2026, 12, 21, 6, 5, tzinfo=UTC)


@pytest.fixture
def telegram():
    return FakeTelegram()


@pytest.fixture
def seeded(db):
    ensure_default_settings(db)
    seed_demo_rooms(db)  # B204: ışık 400 W, klima 2500 W; B205: ışık 300 W
    return db


def add_off(db, room_id, kind, start, hours, reason="10 dakikadır boş"):
    end = start + timedelta(hours=hours)
    db.add(AutoOff(room_id=room_id, kind=kind, commanded_at=start, confirmed_at=start, on_again_at=end, reason=reason))
    db.commit()


def text_of(db, now=MONDAY, include_today=False):
    return report_text(db, load_settings(db), *report_period(now, include_today), now)


def test_rapor_toplami_ve_en_cok_bos_kalanlari_yazar(seeded):
    seeded.get(Setting, "energy_price_tl_per_kwh").value = 1000
    thursday = datetime(2026, 12, 17, 7, 0, tzinfo=UTC)
    add_off(seeded, "B205", "light", thursday, 1)  # 0,3 kWh
    add_off(seeded, "B204", "light", thursday, 2)  # 0,8 kWh
    add_off(seeded, "B204", "ac", thursday, 1.2)  # 3 kWh
    seeded.add(Task(room_id="C302", message="x", status="done", created_at=thursday))
    seeded.add(Task(room_id="C302", message="x", created_at=thursday))
    seeded.commit()

    text = text_of(seeded)
    assert "14 Aralık – 20 Aralık" in text
    assert "4.100,00 TL" in text and "4,1 kWh" in text
    assert "1. B204: 2 sa, 3,8 kWh" in text
    assert "2. B205: 1 sa, 0,3 kWh" in text
    assert "A101" not in text  # hiç kapatılmadı
    assert "C302: 2 görev, 1 tanesi yapıldı" in text
    assert "demo" not in text


def test_otomatik_rapor_yalnizca_gecen_yedi_gunu_sayar(seeded):
    add_off(seeded, "B204", "light", datetime(2026, 12, 13, 7, 0, tzinfo=UTC), 2)  # pazar, aralıktan önce
    assert "tasarruf yok" in text_of(seeded)


def test_demo_kaydi_raporda_belirtilir(seeded):
    from app.services.energy import DEMO_REASON

    add_off(seeded, "B204", "light", datetime(2026, 12, 17, 7, 0, tzinfo=UTC), 2, DEMO_REASON)
    assert "örnek veri" in text_of(seeded)


def test_gonderim_ani():
    weekly = {"report_weekday": 1, "report_hour": 9}
    due = datetime(2026, 12, 21, 6, 0, tzinfo=UTC)
    assert last_due(weekly, MONDAY) == due
    assert last_due(weekly, due - timedelta(minutes=1)) is None  # bir hafta önceki çoktan geçti
    assert last_due(weekly, due + timedelta(hours=23)) == due  # backend geç açıldı
    assert last_due(weekly, due + timedelta(hours=25)) is None
    assert last_due({**weekly, "report_weekday": 0}, MONDAY) is None
    assert last_due({"report_weekday": 7, "report_hour": 23}, MONDAY) == datetime(2026, 12, 20, 20, 0, tzinfo=UTC)


def test_rapor_zamani_gelince_bir_kez_gider(telegram, seeded):
    local = utcnow() + timedelta(hours=3)
    seeded.get(Setting, "report_weekday").value = local.isoweekday()
    seeded.get(Setting, "report_hour").value = local.hour
    seeded.commit()

    async def scenario():
        telegram.offline = True
        with pytest.raises(TelegramError):
            await make_bot(telegram, admin=ADMIN).check_report()
        telegram.offline = False
        await make_bot(telegram, admin=ADMIN).check_report()  # gönderilemeyen yeniden denenir
        await make_bot(telegram, admin=ADMIN).check_report()  # backend yeniden başlamış gibi

    asyncio.run(scenario())
    (sent,) = telegram.sent("sendMessage")
    assert sent["chat_id"] == ADMIN and "haftalık rapor" in sent["text"]


def test_rapor_kapaliyken_gitmez(telegram, seeded):
    seeded.get(Setting, "report_weekday").value = 0
    seeded.commit()
    asyncio.run(make_bot(telegram, admin=ADMIN).check_report())
    assert telegram.calls == []


def test_rapor_komutu_yalnizca_yoneticiye(telegram, seeded):
    (reply,) = ask(telegram, "/rapor")
    assert "yalnızca yönetici" in reply and "TL" not in reply
    telegram.calls.clear()
    telegram.updates = [message("/rapor", chat_id=int(ADMIN))]
    asyncio.run(make_bot(telegram, admin=ADMIN).poll_updates())
    assert "haftalık rapor" in telegram.sent("sendMessage")[0]["text"]


def test_rapor_apisi(admin):
    with SessionLocal() as db:
        seed_demo_rooms(db)
    assert "haftalık rapor" in admin.get("/api/reports/weekly").json()["text"]


def test_rapor_giris_ister(client):
    assert client.get("/api/reports/weekly").status_code == 401
