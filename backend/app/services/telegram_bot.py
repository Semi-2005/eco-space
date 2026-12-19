"""Telegram botu (K1-07, K1-08, K1-14).

- Görevliye görev gönderir, "Yapıldı" butonuyla kapatır.
- Yöneticiye uyarı gönderir: kamera kesildi, görev gecikti (süreler ayarlardan).
- Yöneticiye haftalık enerji raporu gönderir; yönetici `/rapor` yazınca da (`app.services.report`).
- Yazan herkese boş sınıfları söyler: `/bos` ya da "boş sınıf var mı".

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
from datetime import datetime, timedelta
from typing import Any

import httpx2
from sqlalchemy import select
from sqlalchemy.orm import Session, sessionmaker

from app.db import SessionLocal, utcnow
from app.models import Room, Setting, Task
from app.services.empty_rooms import ISTANBUL, FreeRoom, duration_text, find_empty_rooms, until_text
from app.services.report import last_due, report_period, report_text
from app.services.state import load_settings, room_occupancy
from app.services.tasks import complete_task, open_tasks
from app.services.wording import Say, wording

logger = logging.getLogger("uvicorn.error")
logging.getLogger("httpx2").setLevel(logging.WARNING)  # INFO düzeyinde token'lı adresi yazar

POLL_TIMEOUT_SEC = 25
DONE_PREFIX = "done:"
FREE_PREFIX = "free:"
DEFAULT_FREE_MIN = 60
REPORT_CHECK_SEC = 30
# Son otomatik raporun gittiği an; panelde ayar değildir, yeniden başlayınca ikinci kez gitmesin diye saklanır.
REPORT_SENT_KEY = "telegram_report_sent_at"
FREE_DURATIONS = (30, 60, 120, 180)  # paneldeki boş sınıf bulucuyla aynı seçenekler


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


def _room_lines(rooms: list[FreeRoom], now: datetime, say: Say) -> str:
    return "\n".join(f"• {room.name} ({room.capacity} kişilik): {until_text(room, now, say)}" for room in rooms)


class TelegramBot:
    def __init__(
        self,
        token: str,
        chat_id: str,
        admin_chat_id: str = "",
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
        self._admin_chat_id = admin_chat_id.strip()
        self._session_factory = session_factory
        self._interval_sec = interval_sec
        self._retry_sec = retry_sec
        self._offset = 0
        self._shown: dict[int, SentTask] = {}
        # Uyarılar bellekte tutulur; yalnızca bot çalışırken sayım göndermiş kameralar izlenir.
        self._started_at = utcnow()
        self._silent_cameras: set[str] = set()
        self._late_tasks: set[int] = set()

    async def run(self) -> None:
        if not self._chat_id:
            logger.warning("TELEGRAM_CHAT_ID boş: görevler gönderilmeyecek. Numarayı öğrenmek için bota /start yazın")
        if not self._admin_chat_id:
            logger.warning("TELEGRAM_ADMIN_CHAT_ID boş: yöneticiye uyarı gönderilmeyecek")
        try:
            await self._set_menu()
            await asyncio.gather(
                self._forever("görev gönderimi", self.sync_tasks, self._interval_sec),
                self._forever("mesaj alma", self.poll_updates, 0),
                self._forever("yönetici uyarısı", self.check_alerts, self._interval_sec),
                self._forever("haftalık rapor", self.check_report, REPORT_CHECK_SEC),
            )
        finally:
            await self._client.aclose()

    async def _set_menu(self) -> None:
        """Komut menüsü: `/rapor` yalnızca yöneticinin sohbetinde görünür.

        Menü yalnızca açılışta yazılır; kullanım yeri sonradan değişebildiği için metni ikisine de uyar.
        """
        commands = [{"command": "bos", "description": "Şu an nereler boş"}]
        try:
            await self._call("setMyCommands", commands=commands)
            if self._admin_chat_id:
                commands = [*commands, {"command": "rapor", "description": "Son 7 günün enerji raporu"}]
                scope = {"type": "chat", "chat_id": self._admin_chat_id}
                await self._call("setMyCommands", commands=commands, scope=scope)
        except TelegramError as exc:
            logger.info("Telegram komut menüsü ayarlanamadı: %s", exc)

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

    async def _edit(self, chat_id: int | str, message_id: int, text: str, **extra: Any) -> None:
        """Mesajı değiştirir; `reply_markup` verilmezse butonlar da kalkar."""
        try:
            await self._call("editMessageText", chat_id=chat_id, message_id=message_id, text=text, **extra)
        except TelegramError as exc:
            # Mesaj zaten bu haldeyse ya da görevli sildiyse yapılacak bir şey yok.
            if "not modified" not in str(exc) and "not found" not in str(exc):
                raise

    # --- Yöneticiye uyarılar ---

    async def check_alerts(self) -> None:
        """Her olay için bir uyarı gönderir; kamera geri gelince onu da haber verir."""
        if not self._admin_chat_id:
            return
        alerts = await asyncio.to_thread(self._find_alerts, utcnow())
        for text, seen, key, active in alerts:
            await self._call("sendMessage", chat_id=self._admin_chat_id, text=text)
            # Gönderildikten sonra işaretle: gönderilemeyen uyarı yeniden denensin.
            (seen.add if active else seen.discard)(key)

    def _find_alerts(self, now: datetime) -> list[tuple[str, set, Any, bool]]:
        """(metin, izleme kümesi, anahtar, sorun sürüyor mu)"""
        alerts: list[tuple[str, set, Any, bool]] = []
        with self._session_factory() as db:
            settings = load_settings(db)
            camera_wait = timedelta(minutes=float(settings["alert_camera_min"]))
            for room in db.scalars(select(Room).order_by(Room.id)):
                occupancy = room_occupancy(db, room.id, settings, now)
                if occupancy.count is not None:
                    if room.id in self._silent_cameras:
                        alerts.append((f"✅ {room.name}: kamera yeniden sayıyor.", self._silent_cameras, room.id, False))
                elif (
                    room.id not in self._silent_cameras
                    and occupancy.count_ts is not None
                    and occupancy.count_ts >= self._started_at
                    and now - occupancy.count_ts >= camera_wait
                ):
                    silent = duration_text((now - occupancy.count_ts).total_seconds() / 60)
                    text = (
                        f"⚠️ {room.name}: kameradan {silent} süredir sayı gelmiyor. "
                        f"Kişi sayısı bilinmediği için bu {wording(settings)('sınıfta', 'odada')} otomatik kapatma yapılmıyor."
                    )
                    alerts.append((text, self._silent_cameras, room.id, True))

            task_wait = timedelta(minutes=float(settings["alert_task_min"]))
            for task in open_tasks(db):
                if task.id not in self._late_tasks and now - task.created_at >= task_wait:
                    late = duration_text((now - task.created_at).total_seconds() / 60)
                    text = f"⚠️ Görev {late} süredir yapılmadı:\n{task.message}"
                    alerts.append((text, self._late_tasks, task.id, True))
        return alerts

    # --- Haftalık rapor ---

    async def check_report(self) -> None:
        """Günü ve saati gelince raporu yöneticiye bir kez gönderir."""
        if not self._admin_chat_id:
            return
        now = utcnow()
        if await asyncio.to_thread(self._report_due, now):
            await self.send_report(include_today=False)
            await asyncio.to_thread(self._save_report_sent, now)
            logger.info("Haftalık rapor yöneticiye gönderildi")

    def _report_due(self, now: datetime) -> bool:
        with self._session_factory() as db:
            settings = load_settings(db)
            due = last_due(settings, now)
            sent = settings.get(REPORT_SENT_KEY)
            return due is not None and (sent is None or datetime.fromisoformat(sent) < due)

    def _save_report_sent(self, now: datetime) -> None:
        with self._session_factory() as db:
            db.merge(Setting(key=REPORT_SENT_KEY, value=now.isoformat(), description="Son haftalık raporun gittiği an"))
            db.commit()

    async def send_report(self, include_today: bool = True) -> None:
        text = await asyncio.to_thread(self._report_text, include_today)
        await self._call("sendMessage", chat_id=self._admin_chat_id, text=text)

    def _report_text(self, include_today: bool) -> str:
        now = utcnow()
        with self._session_factory() as db:
            return report_text(db, load_settings(db), *report_period(now, include_today), now)

    # --- Gelen mesajlar ve butonlar ---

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
        text = message.get("text", "").strip().lower()
        chat_id = message["chat"]["id"]
        command, _, argument = text.partition(" ")
        command = command.split("@")[0]  # grupta komut "/bos@bot_adi" biçiminde gelir
        if command == "/start":
            await self._call("sendMessage", chat_id=chat_id, text=self._welcome(chat_id, await self._say()))
        elif command == "/bos":
            need_min = int(argument) if argument.isdecimal() and len(argument) <= 4 else DEFAULT_FREE_MIN
            await self._send_empty_rooms(chat_id, need_min)
        elif command == "/rapor":
            if self._admin_chat_id and str(chat_id) == self._admin_chat_id:
                await self.send_report()
            else:
                await self._call("sendMessage", chat_id=chat_id, text="Raporu yalnızca yönetici görebilir.")
        elif message["chat"].get("type", "private") == "private" and text:
            if "boş" in text or "bos" in text:
                await self._send_empty_rooms(chat_id, DEFAULT_FREE_MIN)
            else:
                await self._call("sendMessage", chat_id=chat_id, text=self._prompt(await self._say()))

    async def _say(self) -> Say:
        def load() -> Say:
            with self._session_factory() as db:
                return wording(load_settings(db))

        return await asyncio.to_thread(load)

    @staticmethod
    def _prompt(say: Say) -> str:
        return say("Şu an boş sınıfları görmek için /bos yazın.", "Şu an boş odaları görmek için /bos yazın.")

    def _welcome(self, chat_id: int, say: Say) -> str:
        lines = [f"Merhaba! {self._prompt(say)}"]
        if str(chat_id) == self._chat_id:
            lines.append(f"Boş kalan {say('sınıfların', 'odaların')} görevleri bu sohbete gelecek.")
        if str(chat_id) == self._admin_chat_id:
            lines.append("Yönetici uyarıları ve haftalık rapor bu sohbete gelecek. Raporu şimdi görmek için /rapor yazın.")
        if str(chat_id) not in (self._chat_id, self._admin_chat_id):
            lines.append(
                f"\nBu sohbetin numarası: {chat_id}\n"
                "Yalnızca kurulum için: görevlinin numarası .env dosyasında TELEGRAM_CHAT_ID, "
                "yöneticininki TELEGRAM_ADMIN_CHAT_ID satırına yazılır."
            )
        return "\n".join(lines)

    # --- Boş sınıf sorgusu ---

    async def _send_empty_rooms(self, chat_id: int, need_min: int) -> None:
        text = await asyncio.to_thread(self._empty_rooms_text, need_min)
        await self._call("sendMessage", chat_id=chat_id, text=text, reply_markup=self._duration_buttons(need_min))

    def _empty_rooms_text(self, need_min: int) -> str:
        now = utcnow()
        with self._session_factory() as db:
            empty, unknown = find_empty_rooms(db, now, need_min)
            say = wording(load_settings(db))
        parts = [f"Şu an boş {say('sınıflar', 'odalar')} (en az {duration_text(need_min)}) · {now.astimezone(ISTANBUL):%H:%M}"]
        parts.append(_room_lines(empty, now, say) if empty else f"Bu süre boyunca boş kalacak {say('sınıf', 'oda')} yok.")
        if unknown:
            title = f"{say('Dersi', 'Toplantısı')} yok ama içeride biri olabilir (kişi sayısı bilinmiyor):"
            parts.append(f"{title}\n{_room_lines(unknown, now, say)}")
        return "\n\n".join(parts)

    @staticmethod
    def _duration_buttons(selected: int) -> dict[str, Any]:
        return {
            "inline_keyboard": [
                [
                    {
                        "text": f"✓ {duration_text(minutes)}" if minutes == selected else duration_text(minutes),
                        "callback_data": f"{FREE_PREFIX}{minutes}",
                    }
                    for minutes in FREE_DURATIONS
                ]
            ]
        }

    # --- Butonlar ---

    async def _handle_button(self, query: dict[str, Any]) -> None:
        data = query.get("data", "")
        message = query.get("message")
        minutes = data.removeprefix(FREE_PREFIX)
        if message is not None and data.startswith(FREE_PREFIX) and minutes.isdecimal():
            text = await asyncio.to_thread(self._empty_rooms_text, int(minutes))
            await self._answer(query)
            await self._edit(
                message["chat"]["id"], message["message_id"], text, reply_markup=self._duration_buttons(int(minutes))
            )
            return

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

    async def _answer(self, query: dict[str, Any], text: str = "") -> None:
        try:
            await self._call("answerCallbackQuery", callback_query_id=query["id"], text=text)
        except TelegramError as exc:
            # Bot kapalıyken basılan butonun yanıt süresi geçmiş olabilir; görev yine de kapanır.
            logger.info("Telegram buton yanıtı gönderilemedi: %s", exc)
