"""Karar döngüsü: durumu toplar, `decide` ile eylemleri bulur, MQTT'ye gönderir.

Saf karar mantığı `app.engine.decision` içindedir; bu modül yalnızca
veritabanı, saat ve MQTT ile bağlantıyı kurar.
"""

import asyncio
import json
import logging
from collections.abc import Callable
from datetime import datetime, timedelta
from typing import Any

from pydantic import ValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload, sessionmaker

from app.db import SessionLocal, utcnow
from app.engine.decision import Action, Lesson, RoomState, decide
from app.models import AutoOff, Device, Room, Task
from app.schemas import AcState, LightState
from app.services.state import (
    current_or_next_lesson,
    device_on_since,
    device_states,
    load_settings,
    outside_temperature,
    room_occupancy,
    task_status,
)

logger = logging.getLogger("uvicorn.error")

_STATE_SCHEMAS = {"light": LightState, "ac": AcState}

Publisher = Callable[[Action], bool]


def record_device_state(
    room_id: str,
    kind: str,
    payload: dict[str, Any],
    session_factory: sessionmaker[Session] = SessionLocal,
) -> bool:
    """Cihazın `state` konusuna yayınladığı durumu kaydeder. Bilinmeyen cihazı ve
    sözleşmeye uymayan yükü yok sayar."""
    try:
        state = _STATE_SCHEMAS[kind].model_validate(payload).model_dump()
    except (KeyError, ValidationError):
        logger.warning("Sözleşmeye uymayan durum yok sayıldı: %s/%s %s", room_id, kind, payload)
        return False
    with session_factory() as db:
        device = db.scalars(select(Device).where(Device.room_id == room_id, Device.kind == kind)).first()
        if device is None:
            logger.warning("Kayıtlı olmayan cihazdan durum geldi: %s/%s", room_id, kind)
            return False
        now = utcnow()
        was_on = bool(device.state and device.state.get("on"))
        if not state["on"]:
            device.on_since = None
        elif not was_on:
            device.on_since = now
        _track_auto_off(db, room_id, kind, state["on"], now)
        device.state = state
        device.state_ts = now
        db.commit()
    return True


def _track_auto_off(db: Session, room_id: str, kind: str, on: bool, now: datetime) -> None:
    """Enerji hesabı için: otomatik kapatılan cihaz kapandı mı, yeniden açıldı mı."""
    pending = db.scalars(
        select(AutoOff).where(AutoOff.room_id == room_id, AutoOff.kind == kind, AutoOff.on_again_at.is_(None))
    ).all()
    for event in pending:
        if not on and event.confirmed_at is None:
            event.confirmed_at = now
        elif on and event.confirmed_at is not None:
            event.on_again_at = now


class Controller:
    def __init__(
        self,
        publish: Publisher,
        session_factory: sessionmaker[Session] = SessionLocal,
        resend_after: timedelta = timedelta(seconds=30),
        forecast: Callable[[datetime], float | None] | None = None,
    ) -> None:
        self._publish = publish
        # Ön soğutma için dış sıcaklık (Open-Meteo); yoksa yalnızca elle girilen değer kullanılır.
        self._forecast = forecast
        self._session_factory = session_factory
        # Cihaz yanıt vermezse aynı komut her turda yeniden gönderilmesin.
        self._resend_after = resend_after
        self._last_sent: dict[tuple[str, str, str], datetime] = {}

    def tick(self, now: datetime) -> list[Action]:
        """Bir karar turu; gönderilen komutları ve açılan görevleri döndürür."""
        sent: list[Action] = []
        with self._session_factory() as db:
            settings = load_settings(db)
            rooms = list(db.scalars(select(Room).options(selectinload(Room.devices)).order_by(Room.id)))
            actions: list[Action] = []
            reported_at = {(room.id, d.kind): d.state_ts for room in rooms for d in room.devices}
            for room in rooms:
                occupancy = room_occupancy(db, room.id, settings, now)
                devices = device_states(room)
                on_since = device_on_since(room)
                tasks = task_status(db, room.id)
                lesson = current_or_next_lesson(db, room.id, now) if room.has_iot else None
                outside_c = outside_temperature(settings, self._forecast, lesson.starts_at)[0] if lesson else None
                state = RoomState(
                    room_id=room.id,
                    name=room.name,
                    capacity=room.capacity,
                    has_iot=room.has_iot,
                    count=occupancy.count,
                    empty_since=occupancy.empty_since,
                    light=devices["light"],
                    ac=devices["ac"],
                    light_on_since=on_since["light"],
                    ac_on_since=on_since["ac"],
                    has_open_task=tasks.has_open,
                    last_task_at=tasks.last_created_at,
                    lesson=Lesson(
                        title=lesson.title,
                        starts_at=lesson.starts_at,
                        ends_at=lesson.ends_at,
                        expected_count=lesson.expected_count,
                        is_exam=lesson.is_exam,
                    )
                    if lesson
                    else None,
                    outside_c=outside_c,
                )
                actions.extend(decide(state, settings, now))

            # Görevler veritabanına yazılır; Telegram botu (K1-07) açık görevleri oradan alır.
            # Aynı görevin tekrarını `has_open_task` / `last_task_at` önler.
            for action in actions:
                if action.device == "task":
                    db.add(Task(room_id=action.room_id, message=action.payload["message"], created_at=now))
                    sent.append(action)
                    logger.info("%s görevliye görev: %s", action.room_id, action.payload["message"])
            db.commit()

        for action in actions:
            if action.device == "task":
                continue
            key = (action.room_id, action.device, json.dumps(action.payload, sort_keys=True))
            last = self._last_sent.get(key)
            if last is not None and now - last < self._resend_after:
                # Cihaz komuttan sonra yeni durum bildirdiyse (örn. ışık elle yeniden
                # açıldı) beklemeden yeniden gönderilir; bildirmediyse yanıt beklenir.
                reported = reported_at.get((action.room_id, action.device))
                if reported is None or reported <= last:
                    continue
            # Kayıt komuttan ÖNCE açılır: cihaz "kapandım" bildirimini kayıt yazılmadan gönderebilir.
            new_event = self._open_auto_off(action, now) if action.payload == {"on": False} else None
            if self._publish(action):
                self._last_sent[key] = now
                sent.append(action)
                logger.info("%s %s → %s (%s)", action.room_id, action.device, action.payload, action.reason)
            else:
                if new_event is not None:
                    self._drop_auto_off(new_event)
                logger.warning("%s %s komutu gönderilemedi: MQTT bağlı değil", action.room_id, action.device)
        return sent

    def _open_auto_off(self, action: Action, now: datetime) -> int | None:
        """Enerji hesabı için kapatma kaydı açar; aynı cihaz için açık kayıt varsa None."""
        with self._session_factory() as db:
            open_event = db.scalars(
                select(AutoOff.id).where(
                    AutoOff.room_id == action.room_id, AutoOff.kind == action.device, AutoOff.on_again_at.is_(None)
                )
            ).first()
            if open_event is not None:
                return None
            event = AutoOff(room_id=action.room_id, kind=action.device, commanded_at=now, reason=action.reason)
            db.add(event)
            db.commit()
            return event.id

    def _drop_auto_off(self, event_id: int) -> None:
        """Komut gönderilemediyse kaydı geri alır."""
        with self._session_factory() as db:
            event = db.get(AutoOff, event_id)
            if event is not None and event.confirmed_at is None:
                db.delete(event)
                db.commit()

    async def run(self, interval_sec: float) -> None:
        while True:
            try:
                await asyncio.to_thread(self.tick, utcnow())
            except Exception:
                logger.exception("Karar turu başarısız")
            await asyncio.sleep(interval_sec)
