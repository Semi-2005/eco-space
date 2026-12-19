"""Telegram botu testleri (K1-07): sahte Telegram ile, internete çıkmaz."""

import asyncio
import json

import httpx2
import pytest

from app.db import SessionLocal
from app.models import Task
from app.seed import seed_demo_rooms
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


def make_bot(telegram, chat_id=CHAT):
    return TelegramBot(TOKEN, chat_id, transport=httpx2.MockTransport(telegram.handle))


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
