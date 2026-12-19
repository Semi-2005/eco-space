"""Karar mantığı (docs/contracts.md, 5. sözleşme).

`decide` saf bir fonksiyondur: veritabanına, MQTT'ye ve sistem saatine
dokunmaz. Eşikler `settings` ile, zaman `now` (UTC) ile gelir; aynı girdi
her zaman aynı eylemleri üretir.

Şu an tek kural var (K2-05): sınıf `light_off_after_min` dakika kesintisiz
boşsa ve ışık açıksa ışığı kapat. Klima ve kademeler K2-06/K2-07 ile gelecek.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any


@dataclass(frozen=True)
class RoomState:
    room_id: str
    has_iot: bool
    count: int | None  # bilinmiyorsa None
    empty_since: datetime | None  # o andan beri kesintisiz boş; boş değilse None
    light: dict[str, Any] | None  # cihazın bildirdiği son durum
    ac: dict[str, Any] | None


@dataclass(frozen=True)
class Action:
    room_id: str
    device: str  # "light" | "ac"
    payload: dict[str, Any]  # MQTT `set` yükü
    reason: str


def _is_on(device_state: dict[str, Any] | None) -> bool:
    return bool(device_state and device_state.get("on"))


def decide(state: RoomState, settings: dict[str, Any], now: datetime) -> list[Action]:
    # IoT'siz sınıflar için görevliye görev K2-09 ile gelecek.
    if not state.has_iot:
        return []
    # Kare gelmiyorsa sayı bilinmiyor; bilinmeyen sayıya dayanarak kapatma yapılmaz.
    if state.count is None:
        return []

    actions: list[Action] = []
    if state.count == 0 and state.empty_since is not None and _is_on(state.light):
        wait_min = float(settings["light_off_after_min"])
        if now - state.empty_since >= timedelta(minutes=wait_min):
            actions.append(
                Action(
                    room_id=state.room_id,
                    device="light",
                    payload={"on": False},
                    reason=f"{wait_min:g} dakikadır boş",
                )
            )
    return actions
