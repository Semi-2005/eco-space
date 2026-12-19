"""Telegram botu testleri (K1-07): sahte Telegram ile, internete çıkmaz."""

import asyncio
import json
from datetime import timedelta

import httpx2
import pytest

from app.db import SessionLocal, utcnow
from app.models import OccupancyReading, Schedule, Setting, Task
from app.seed import ensure_default_settings, seed_demo_rooms
from app.services.tasks import complete_task
from app.services.telegram_bot import TelegramBot, TelegramError

CHAT = "987654321"
TOKEN = "123456:gizli-token"


class FakeTelegram:
    def __init__(self):
        self.calls = []
        self.updates = []
        self.offline = False

    def handle(self, request):
        if self.offline:
            raise httpx2.ConnectError(f"bağlanılamadı: {request.url}")
        method = request.url.path.rsplit("/", 1)[1]
        params = json.loads(request.content)
        result = True
        if method == "getUpdates":
            result, self.updates = self.updates, []
        else:
            self.calls.append((method, params))
        if method == "sendMessage":
            result = {"message_id": 100 + len(self.calls)}
        return httpx2.Response(200, json={"ok": True, "result": result})

    def sent(self, method):
        return [params for name, params in self.calls if name == method]


@pytest.fixture
def telegram():
    return FakeTelegram()


@pytest.fixture
def task_id(db):
    seed_demo_rooms(db)
    task = Task(room_id="C302", message="C302 15 dakikadır boş, ışığı ve klimayı kapatın")
    db.add(task)
    db.commit()
    return task.id


def make_bot(telegram, chat_id=CHAT, admin=""):
    return TelegramBot(TOKEN, chat_id, admin, transport=httpx2.MockTransport(telegram.handle))


def button(task_id, chat_id=int(CHAT), message_id=101):
    return {
        "update_id": 7,
        "callback_query": {
            "id": "q1",
            "data": f"done:{task_id}",
            "message": {"message_id": message_id, "chat": {"id": chat_id}},
        },
    }


def status(task_id):
    with SessionLocal() as db:
        return db.get(Task, task_id).status


def test_yeni_gorev_butonla_bir_kez_gonderilir(telegram, task_id):
    async def scenario():
        await make_bot(telegram).sync_tasks()
        await make_bot(telegram).sync_tasks()  # backend yeniden başlamış gibi

    asyncio.run(scenario())
    (message,) = telegram.sent("sendMessage")
    assert message["chat_id"] == CHAT
    assert "C302" in message["text"]
    assert message["reply_markup"]["inline_keyboard"] == [[{"text": "Yapıldı", "callback_data": f"done:{task_id}"}]]


def test_yapildi_butonu_gorevi_kapatir(telegram, task_id):
    async def scenario():
        bot = make_bot(telegram)
        await bot.sync_tasks()
        telegram.updates = [button(task_id)]
        await bot.poll_updates()
        await bot.sync_tasks()

    asyncio.run(scenario())
    assert status(task_id) == "done"
    assert len(telegram.sent("answerCallbackQuery")) == 1
    (edit,) = telegram.sent("editMessageText")
    assert edit["message_id"] == 101 and edit["text"].startswith("✅ Yapıldı") and "reply_markup" not in edit


def test_baska_sohbet_gorevi_kapatamaz(telegram, task_id):
    telegram.updates = [button(task_id, chat_id=555)]
    asyncio.run(make_bot(telegram).poll_updates())
    assert status(task_id) == "open"
    assert telegram.sent("editMessageText") == []


def test_panelden_kapatilan_gorevin_mesaji_guncellenir(telegram, task_id):
    async def scenario():
        bot = make_bot(telegram)
        await bot.sync_tasks()
        with SessionLocal() as db:
            complete_task(db, task_id)
        await bot.sync_tasks()
        await bot.sync_tasks()

    asyncio.run(scenario())
    (edit,) = telegram.sent("editMessageText")
    assert edit["text"].startswith("✅ Yapıldı")


def test_start_sohbet_numarasini_soyler(telegram, db):
    telegram.updates = [{"update_id": 1, "message": {"text": "/start", "chat": {"id": 42}}}]
    asyncio.run(make_bot(telegram, chat_id="").poll_updates())
    (reply,) = telegram.sent("sendMessage")
    assert reply["chat_id"] == 42 and "42" in reply["text"]


def test_sohbet_numarasi_yoksa_gorev_gonderilmez(telegram, task_id):
    asyncio.run(make_bot(telegram, chat_id="").sync_tasks())
    assert telegram.calls == []


def test_internet_yoksa_gorev_sonra_gonderilir_ve_token_hataya_sizmaz(telegram, task_id):
    async def scenario():
        bot = make_bot(telegram)
        telegram.offline = True
        with pytest.raises(TelegramError) as error:
            await bot.sync_tasks()
        assert "gizli" not in str(error.value) and error.value.__suppress_context__
        telegram.offline = False
        await bot.sync_tasks()

    asyncio.run(scenario())
    assert len(telegram.sent("sendMessage")) == 1


# --- Boş sınıf sorgusu (K1-08) ---


def message(text, chat_id=42, chat_type="private"):
    return {"update_id": 1, "message": {"text": text, "chat": {"id": chat_id, "type": chat_type}}}


@pytest.fixture
def rooms(db):
    """A101 boş, B204 boş ama 40 dk sonra dersi var, B205 dolu, C302 bilinmiyor."""
    ensure_default_settings(db)
    seed_demo_rooms(db)
    now = utcnow()
    db.query(Schedule).delete()
    for room_id, count in (("A101", 0), ("B204", 0), ("B205", 12)):
        db.add(OccupancyReading(room_id=room_id, count=count, ts=now))
    db.add(Schedule(room_id="B204", title="Fizik", starts_at=now + timedelta(minutes=40), ends_at=now + timedelta(hours=2)))
    db.add(
        Schedule(
            room_id="A101", title="İptal", cancelled=True, starts_at=now - timedelta(minutes=5), ends_at=now + timedelta(hours=1)
        )
    )
    db.commit()


def ask(telegram, text, **kwargs):
    telegram.updates = [message(text, **kwargs)]
    asyncio.run(make_bot(telegram).poll_updates())
    return [call["text"] for call in telegram.sent("sendMessage")]


@pytest.mark.parametrize("text", ["/bos", "/bos@EcoBot", "Boş sınıf var mı?", "BOŞ SINIF"])
def test_bos_siniflar_sorulur(telegram, rooms, text):
    (reply,) = ask(telegram, text)
    free, unknown = reply.split("bilinmiyor")
    assert "A101" in free  # iptal edilen ders yok sayılır
    assert "B204" not in reply  # 1 saatten önce dersi var
    assert "B205" not in reply  # dolu
    assert "C302" not in free and "C302" in unknown


def test_sure_secilebilir(telegram, rooms):
    (reply,) = ask(telegram, "/bos 30")
    assert "B204" in reply


def test_sure_butonu_ayni_mesaji_gunceller(telegram, rooms):
    telegram.updates = [
        {"update_id": 3, "callback_query": {"id": "q", "data": "free:30", "message": {"message_id": 9, "chat": {"id": 42}}}}
    ]
    asyncio.run(make_bot(telegram).poll_updates())
    (edit,) = telegram.sent("editMessageText")
    assert edit["message_id"] == 9 and "B204" in edit["text"]
    assert [b["text"] for b in edit["reply_markup"]["inline_keyboard"][0]] == ["✓ 30 dk", "1 sa", "2 sa", "3 sa"]


def test_grupta_sohbete_karismaz(telegram, rooms):
    assert ask(telegram, "boş boş konuşmayın", chat_type="group") == []
    assert len(ask(telegram, "/bos@EcoBot", chat_type="group")) == 1


# --- Yönetici uyarıları (K1-08) ---

ADMIN = "111222333"


def add_reading(count, ago_sec, room_id="B204"):
    with SessionLocal() as db:
        db.add(OccupancyReading(room_id=room_id, count=count, ts=utcnow() - timedelta(seconds=ago_sec)))
        db.commit()


def alerts(telegram):
    assert all(call["chat_id"] == ADMIN for call in telegram.sent("sendMessage"))
    return [call["text"] for call in telegram.sent("sendMessage")]


def test_kamera_kesilince_bir_uyari_donunce_bir_haber(telegram, db):
    ensure_default_settings(db)  # alert_camera_min = 5
    seed_demo_rooms(db)

    async def scenario():
        bot = make_bot(telegram, admin=ADMIN)
        bot._started_at -= timedelta(hours=1)
        add_reading(3, ago_sec=4 * 60)
        await bot.check_alerts()
        assert alerts(telegram) == []  # 5 dakika dolmadı
        db.get(Setting, "alert_camera_min").value = 3  # panelden değişti
        db.commit()
        await bot.check_alerts()
        await bot.check_alerts()
        assert len(alerts(telegram)) == 1 and "B204" in alerts(telegram)[0]
        add_reading(0, ago_sec=1)
        await bot.check_alerts()
        await bot.check_alerts()

    asyncio.run(scenario())
    assert len(alerts(telegram)) == 2 and "yeniden sayıyor" in alerts(telegram)[1]


def test_bot_acilmadan_once_kapanan_kamera_icin_uyari_gitmez(telegram, db):
    ensure_default_settings(db)
    seed_demo_rooms(db)
    add_reading(3, ago_sec=3600)
    asyncio.run(make_bot(telegram, admin=ADMIN).check_alerts())
    assert alerts(telegram) == []


def test_geciken_gorev_icin_bir_uyari(telegram, task_id, db):
    ensure_default_settings(db)  # alert_task_min = 30

    async def scenario():
        bot = make_bot(telegram, admin=ADMIN)
        await bot.check_alerts()
        assert alerts(telegram) == []
        db.get(Task, task_id).created_at = utcnow() - timedelta(minutes=31)
        db.commit()
        telegram.offline = True
        with pytest.raises(TelegramError):
            await bot.check_alerts()  # gönderilemeyen uyarı kaybolmaz
        telegram.offline = False
        await bot.check_alerts()
        await bot.check_alerts()

    asyncio.run(scenario())
    (text,) = alerts(telegram)
    assert "31 dk" in text and "C302" in text


def test_yonetici_sohbeti_yoksa_uyari_gitmez(telegram, task_id, db):
    ensure_default_settings(db)
    db.get(Task, task_id).created_at = utcnow() - timedelta(hours=2)
    db.commit()
    asyncio.run(make_bot(telegram).check_alerts())
    assert telegram.calls == []
