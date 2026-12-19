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
from app.engine.decision import Action, RoomState, decide
from app.models import Device, Room
from app.schemas import AcState, LightState
from app.services.state import device_states, load_settings, room_occupancy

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
        device.state = state
        device.state_ts = utcnow()
        db.commit()
    return True


class Controller:
    def __init__(
        self,
        publish: Publisher,
        session_factory: sessionmaker[Session] = SessionLocal,
        resend_after: timedelta = timedelta(seconds=30),
    ) -> None:
        self._publish = publish
        self._session_factory = session_factory
        # Cihaz yanıt vermezse aynı komut her turda yeniden gönderilmesin.
        self._resend_after = resend_after
        self._last_sent: dict[tuple[str, str, str], datetime] = {}

    def tick(self, now: datetime) -> list[Action]:
        """Bir karar turu; gönderilen eylemleri döndürür."""
        with self._session_factory() as db:
            settings = load_settings(db)
            rooms = list(db.scalars(select(Room).options(selectinload(Room.devices)).order_by(Room.id)))
            actions: list[Action] = []
            for room in rooms:
                occupancy = room_occupancy(db, room.id, settings, now)
                devices = device_states(room)
                state = RoomState(
                    room_id=room.id,
                    has_iot=room.has_iot,
                    count=occupancy.count,
                    empty_since=occupancy.empty_since,
                    light=devices["light"],
                    ac=devices["ac"],
                )
                actions.extend(decide(state, settings, now))

        sent = []
        for action in actions:
            key = (action.room_id, action.device, json.dumps(action.payload, sort_keys=True))
            last = self._last_sent.get(key)
            if last is not None and now - last < self._resend_after:
                continue
            if self._publish(action):
                self._last_sent[key] = now
                sent.append(action)
                logger.info("%s %s → %s (%s)", action.room_id, action.device, action.payload, action.reason)
            else:
                logger.warning("%s %s komutu gönderilemedi: MQTT bağlı değil", action.room_id, action.device)
        return sent

    async def run(self, interval_sec: float) -> None:
        while True:
            try:
                await asyncio.to_thread(self.tick, utcnow())
            except Exception:
                logger.exception("Karar turu başarısız")
            await asyncio.sleep(interval_sec)
