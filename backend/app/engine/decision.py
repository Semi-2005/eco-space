"""Karar mantığı (docs/contracts.md, 5. sözleşme).

`decide` saf bir fonksiyondur: veritabanına, MQTT'ye ve sistem saatine
dokunmaz. Eşikler `settings` ile, zaman `now` (UTC) ile gelir; aynı girdi
her zaman aynı eylemleri üretir.

Kurallar:

1. Sayı bilinmiyorsa (kare gelmiyor) hiçbir şey yapılmaz; bilinmeyen sayıya
   dayanarak cihaz kapatılmaz, görev verilmez.
2. IoT'li sınıf boşsa ışık `light_off_after_min`, klima `ac_off_after_min`
   dakika sonra kapatılır. Süre, sınıfın boşaldığı andan ya da cihazın
   açıldığı andan (hangisi sonraysa) sayılır: boş sınıfta elle açılan ışık
   hemen geri kapanmaz.
3. Klima açıksa kademesi ve hedef sıcaklığı doluluk yüzdesine göre ayarlanır
   (`ac_tiers`, bkz. `app.engine.tiers`). Klima kendiliğinden açılmaz.
4. IoT'si olmayan sınıf `task_after_min` dakika boşsa görevliye görev verilir.
   Her boş kalma dönemi için en fazla bir görev; açık görev varken yenisi yok.

Işık kendiliğinden açılmaz: ışığı sınıfa giren kişi açar (takım kararı, kapı 8).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any, Literal

from app.engine.tiers import occupancy_pct, tier_for

Target = Literal["light", "ac", "task"]


@dataclass(frozen=True)
class RoomState:
    room_id: str
    capacity: int
    has_iot: bool
    count: int | None  # bilinmiyorsa None
    empty_since: datetime | None  # o andan beri kesintisiz boş; boş değilse None
    light: dict[str, Any] | None  # cihazın bildirdiği son durum
    ac: dict[str, Any] | None
    light_on_since: datetime | None = None  # ışığın en son açıldığı an; bilinmiyorsa None
    ac_on_since: datetime | None = None
    has_open_task: bool = False  # IoT'siz sınıf için kapanmamış görev var mı
    last_task_at: datetime | None = None  # sınıfa verilen son görevin zamanı


@dataclass(frozen=True)
class Action:
    room_id: str
    device: Target  # "light" | "ac": MQTT `set` komutu; "task": görevliye görev
    payload: dict[str, Any]  # light/ac için MQTT `set` yükü; task için {"message": ...}
    reason: str


def _is_on(device_state: dict[str, Any] | None) -> bool:
    return bool(device_state and device_state.get("on"))


def _empty_for(state: RoomState, on_since: datetime | None, now: datetime) -> timedelta | None:
    """Sınıf boşsa, cihazın boş sınıfta ne kadardır açık olduğu."""
    if state.count != 0 or state.empty_since is None:
        return None
    start = state.empty_since if on_since is None else max(state.empty_since, on_since)
    return now - start


def _waited(elapsed: timedelta | None, wait_min: Any) -> bool:
    return elapsed is not None and elapsed >= timedelta(minutes=float(wait_min))


def _duration_text(elapsed: timedelta) -> str:
    minutes = int(elapsed.total_seconds() // 60)
    if minutes >= 1:
        return f"{minutes} dakikadır"
    return f"{int(elapsed.total_seconds())} saniyedir"


def _switch_off(state: RoomState, device: Target, wait_min: Any) -> Action:
    return Action(
        room_id=state.room_id,
        device=device,
        payload={"on": False},
        reason=f"{float(wait_min):g} dakikadır boş",
    )


def _staff_task(state: RoomState, settings: dict[str, Any], now: datetime) -> list[Action]:
    elapsed = _empty_for(state, None, now)
    if not _waited(elapsed, settings["task_after_min"]) or state.has_open_task:
        return []
    # Bu boş kalma döneminde zaten görev verildiyse (ve yapıldıysa) yenisi verilmez.
    if state.last_task_at is not None and state.empty_since is not None and state.last_task_at >= state.empty_since:
        return []
    assert elapsed is not None
    message = f"{state.room_id} {_duration_text(elapsed)} boş. Işık ve klima açıksa kapatın."
    return [Action(room_id=state.room_id, device="task", payload={"message": message}, reason="IoT yok, sınıf boş")]


def _ac_tier(state: RoomState, settings: dict[str, Any]) -> list[Action]:
    assert state.count is not None and state.ac is not None
    desired = tier_for(state.count, state.capacity, settings["ac_tiers"])
    if state.ac.get("tier") == desired.tier and state.ac.get("target_c") == desired.target_c:
        return []
    pct = occupancy_pct(state.count, state.capacity)
    return [
        Action(
            room_id=state.room_id,
            device="ac",
            payload={"on": True, "tier": desired.tier, "target_c": desired.target_c},
            reason=f"doluluk %{pct:.0f} → kademe {desired.tier}, {desired.target_c:g} °C",
        )
    ]


def decide(state: RoomState, settings: dict[str, Any], now: datetime) -> list[Action]:
    if state.count is None:
        return []
    if not state.has_iot:
        return _staff_task(state, settings, now)

    actions: list[Action] = []
    if _is_on(state.light) and _waited(_empty_for(state, state.light_on_since, now), settings["light_off_after_min"]):
        actions.append(_switch_off(state, "light", settings["light_off_after_min"]))

    if _is_on(state.ac):
        if _waited(_empty_for(state, state.ac_on_since, now), settings["ac_off_after_min"]):
            actions.append(_switch_off(state, "ac", settings["ac_off_after_min"]))
        else:
            actions.extend(_ac_tier(state, settings))
    return actions
