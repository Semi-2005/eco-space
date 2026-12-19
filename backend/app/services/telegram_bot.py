"""Telegram botu (K1-07): görevliye görev gönderir, "Yapıldı" butonuyla kapatır.

Görevleri karar döngüsü açar (`app.services.control`). Bot açık görevleri
veritabanından okur, `TELEGRAM_CHAT_ID` sohbetine gönderir ve mesajın numarasını
göreve yazar; böylece yeniden başlayınca aynı görevi ikinci kez göndermez.
Görev panelden kapatılırsa Telegram'daki mesaj da güncellenir.

Telegram'a ulaşılamazsa backend çalışmaya devam eder, bot yeniden dener.
Bot token'ı istek adresinin içinde olduğu için adresler hiç loglanmaz.
"""

import asyncio
import logging
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx2
from sqlalchemy.orm import Session, sessionmaker

from app.db import SessionLocal
from app.models import Task
from app.services.tasks import complete_task, open_tasks

logger = logging.getLogger("uvicorn.error")
logging.getLogger("httpx2").setLevel(logging.WARNING)  # INFO düzeyinde token'lı adresi yazar

ISTANBUL = timezone(timedelta(hours=3))
POLL_TIMEOUT_SEC = 25
DONE_PREFIX = "done:"


class TelegramError(Exception):
    """Telegram'a ulaşılamadı ya da istek reddedildi. Mesajı token içermez."""


@dataclass(frozen=True)
class SentTask:
    """Görevlinin sohbetinde butonuyla duran görev."""

    message_id: int
    text: str


def _done_text(text: str, done_at: datetime | None) -> str:
    at = f" · {done_at.astimezone(ISTANBUL):%H:%M}" if done_at else ""
    return f"✅ Yapıldı{at}\n{text}"


class TelegramBot:
    def __init__(
        self,
        token: str,
        chat_id: str,
        session_factory: sessionmaker[Session] = SessionLocal,
        transport: httpx2.AsyncBaseTransport | None = None,
        interval_sec: float = 2.0,
        retry_sec: float = 10.0,
    ) -> None:
        self._client = httpx2.AsyncClient(
            base_url=f"https://api.telegram.org/bot{token}/",
            timeout=httpx2.Timeout(10.0, read=POLL_TIMEOUT_SEC + 10),
            transport=transport,
        )
        self._chat_id = chat_id.strip()
        self._session_factory = session_factory
        self._interval_sec = interval_sec
        self._retry_sec = retry_sec
        self._offset = 0
        self._shown: dict[int, SentTask] = {}

    async def run(self) -> None:
        if not self._chat_id:
            logger.warning("TELEGRAM_CHAT_ID boş: görevler gönderilmeyecek. Numarayı öğrenmek için bota /start yazın")
        try:
            await asyncio.gather(
                self._forever("görev gönderimi", self.sync_tasks, self._interval_sec),
                self._forever("mesaj alma", self.poll_updates, 0),
            )
        finally:
            await self._client.aclose()

    async def _forever(self, name: str, step, pause_sec: float) -> None:
        last_error: str | None = None
        while True:
            try:
                await step()
                error = None
            except TelegramError as exc:
                error = str(exc)
            except Exception:
                logger.exception("Telegram %s başarısız", name)
                error = "beklenmeyen hata"
            # Aynı hata her denemede yeniden yazılmasın.
            if error != last_error:
                if error:
                    logger.warning("Telegram %s: %s", name, error)
                else:
                    logger.info("Telegram %s düzeldi", name)
                last_error = error
            await asyncio.sleep(self._retry_sec if error else pause_sec)

    async def _call(self, method: str, **params: Any) -> Any:
        try:
            response = await self._client.post(method, json=params)
            data = response.json()
        except httpx2.HTTPError as exc:
            raise TelegramError(f"ulaşılamıyor ({type(exc).__name__})") from None
        except ValueError:
            raise TelegramError(f"anlaşılmayan yanıt (HTTP {response.status_code})") from None
        if not data.get("ok"):
            raise TelegramError(f"{method} reddedildi: {data.get('description', response.status_code)}")
        return data["result"]

    # --- Görevleri gönderme ---

    async def sync_tasks(self) -> None:
        """Yeni görevleri gönderir, başka yerden (panel) kapatılanların mesajını günceller."""
        if not self._chat_id:
            return
        new, shown = await asyncio.to_thread(self._load_open)
        closed = {task_id: sent for task_id, sent in self._shown.items() if task_id not in shown}
        self._shown = shown | closed

        for task_id, text in new:
            message = await self._call(
                "sendMessage",
                chat_id=self._chat_id,
                text=text,
                reply_markup={"inline_keyboard": [[{"text": "Yapıldı", "callback_data": f"{DONE_PREFIX}{task_id}"}]]},
            )
            await asyncio.to_thread(self._save_message_id, task_id, message["message_id"])
            self._shown[task_id] = SentTask(message["message_id"], text)

        for task_id, sent in closed.items():
            exists, done_at = await asyncio.to_thread(self._done_at, task_id)
            text = _done_text(sent.text, done_at) if exists else f"Görev kaldırıldı\n{sent.text}"
            await self._edit(self._chat_id, sent.message_id, text)
            self._shown.pop(task_id, None)

    def _load_open(self) -> tuple[list[tuple[int, str]], dict[int, SentTask]]:
        with self._session_factory() as db:
            tasks = open_tasks(db)
            new = [(task.id, task.message) for task in tasks if task.telegram_message_id is None]
            shown = {
                task.id: SentTask(task.telegram_message_id, task.message)
                for task in tasks
                if task.telegram_message_id is not None
            }
            return new, shown

    def _save_message_id(self, task_id: int, message_id: int) -> None:
        with self._session_factory() as db:
            task = db.get(Task, task_id)
            if task is not None:
                task.telegram_message_id = message_id
                db.commit()

    def _done_at(self, task_id: int) -> tuple[bool, datetime | None]:
        with self._session_factory() as db:
            task = db.get(Task, task_id)
            return task is not None, task.done_at if task else None

    async def _edit(self, chat_id: int | str, message_id: int, text: str) -> None:
        """Mesajı değiştirir; yeni metinde buton olmadığı için buton da kalkar."""
        try:
            await self._call("editMessageText", chat_id=chat_id, message_id=message_id, text=text)
        except TelegramError as exc:
            # Mesaj zaten bu haldeyse ya da görevli sildiyse yapılacak bir şey yok.
            if "not modified" not in str(exc) and "not found" not in str(exc):
                raise

    # --- Görevliden gelenler ---

    async def poll_updates(self) -> None:
        """Yeni mesaj ve buton basışlarını bekler (uzun yoklama), sırayla işler."""
        updates = await self._call(
            "getUpdates",
            offset=self._offset,
            timeout=POLL_TIMEOUT_SEC,
            allowed_updates=["message", "callback_query"],
        )
        for update in updates:
            # Önce ilerlet: işlenemeyen tek bir güncelleme botu sonsuza dek takmasın.
            self._offset = update["update_id"] + 1
            if "callback_query" in update:
                await self._handle_button(update["callback_query"])
            elif "message" in update:
                await self._handle_message(update["message"])

    async def _handle_message(self, message: dict[str, Any]) -> None:
        # Grupta komut "/start@bot_adi" biçiminde gelir.
        command = message.get("text", "").split(maxsplit=1)[:1]
        if not command or command[0].split("@")[0] != "/start":
            return
        chat_id = message["chat"]["id"]
        if str(chat_id) == self._chat_id:
            text = "Hazır. Boş kalan sınıfların görevleri bu sohbete gelecek."
        else:
            text = (
                f"Bu sohbetin numarası: {chat_id}\n"
                "Görevlerin buraya gelmesi için numarayı .env dosyasındaki TELEGRAM_CHAT_ID satırına yazıp "
                "backend'i yeniden başlatın."
            )
        await self._call("sendMessage", chat_id=chat_id, text=text)

    async def _handle_button(self, query: dict[str, Any]) -> None:
        data = query.get("data", "")
        message = query.get("message")
        task_id = data.removeprefix(DONE_PREFIX)
        if message is None or not data.startswith(DONE_PREFIX) or not task_id.isdigit():
            await self._answer(query, "Bu buton artık geçerli değil.")
            return
        if str(message["chat"]["id"]) != self._chat_id:
            await self._answer(query, "Bu görevi yalnızca görevli kapatabilir.")
            return

        self._shown.pop(int(task_id), None)  # mesajı burada güncelliyoruz, sync_tasks tekrar etmesin
        result = await asyncio.to_thread(self._complete, int(task_id))
        if result is None:
            await self._answer(query, "Bu görev artık yok.")
            await self._edit(message["chat"]["id"], message["message_id"], "Görev kaldırıldı")
            return
        await self._answer(query, "Teşekkürler, görev kapatıldı.")
        await self._edit(message["chat"]["id"], message["message_id"], _done_text(*result))

    def _complete(self, task_id: int) -> tuple[str, datetime | None] | None:
        with self._session_factory() as db:
            task = complete_task(db, task_id)
            if task is None:
                return None
            logger.info("%s görevi Telegram'dan kapatıldı", task.room_id)
            return task.message, task.done_at

    async def _answer(self, query: dict[str, Any], text: str) -> None:
        try:
            await self._call("answerCallbackQuery", callback_query_id=query["id"], text=text)
        except TelegramError as exc:
            # Bot kapalıyken basılan butonun yanıt süresi geçmiş olabilir; görev yine de kapanır.
            logger.info("Telegram buton yanıtı gönderilemedi: %s", exc)
