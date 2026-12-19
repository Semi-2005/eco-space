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
5. Ön soğutma (K2-12): iptal edilmemiş bir dersten `plan_precool` kadar dakika
   önce klima, beklenen kalabalığa göre kademede açılır. Bu pencerede kapatma ve
   doluluk kuralları klimaya dokunmaz; kişi sayısı bilinmese de çalışır.
   Ders başladıktan sonra sınıf boşsa klima en az `ac_off_after_min` dakika daha
   açık kalır (bekleme, dersin başladığı andan da sayılır), ders saatinde boş
   sınıfta kademe düşürülmez.

Işık kendiliğinden açılmaz: ışığı sınıfa giren kişi açar (takım kararı, kapı 8).
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from app.engine.precool import plan_precool
from app.engine.tiers import occupancy_pct, tier_for

ISTANBUL = timezone(timedelta(hours=3))  # Türkiye'de yaz saati yok

Target = Literal["light", "ac", "task"]


@dataclass(frozen=True)
class Lesson:
    """Sınıfın şu anki ya da sıradaki (iptal edilmemiş) dersi."""

    title: str
    starts_at: datetime
    ends_at: datetime
    expected_count: int
    is_exam: bool = False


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
    lesson: Lesson | None = None  # şu anki ya da sıradaki ders
    outside_c: float | None = None  # dersin başladığı saat için dış sıcaklık; bilinmiyorsa None
    name: str | None = None  # görev metnindeki ad; verilmezse sınıf kodu


@dataclass(frozen=True)
class Action:
    room_id: str
    device: Target  # "light" | "ac": MQTT `set` komutu; "task": görevliye görev
    payload: dict[str, Any]  # light/ac için MQTT `set` yükü; task için {"message": ...}
    reason: str


def _is_on(device_state: dict[str, Any] | None) -> bool:
    return bool(device_state and device_state.get("on"))


def _empty_for(
    state: RoomState, on_since: datetime | None, now: datetime, not_before: datetime | None = None
) -> timedelta | None:
    """Sınıf boşsa, cihazın boş sınıfta ne kadardır açık olduğu."""
    if state.count != 0 or state.empty_since is None:
        return None
    start = max(t for t in (state.empty_since, on_since, not_before) if t is not None)
    return now - start


def _lesson_running(state: RoomState, now: datetime) -> bool:
    return state.lesson is not None and state.lesson.starts_at <= now < state.lesson.ends_at


def _precool(state: RoomState, settings: dict[str, Any], now: datetime) -> tuple[bool, list[Action]]:
    """Ön soğutma penceresinde mi; öyleyse gereken klima komutu."""
    lesson = state.lesson
    if lesson is None:
        return False, []
    plan = plan_precool(state.outside_c, lesson.expected_count, state.capacity, lesson.is_exam, settings)
    if not lesson.starts_at - timedelta(minutes=plan.minutes) <= now < lesson.starts_at:
        return False, []
    ac = state.ac or {}
    if ac.get("on") and ac.get("tier") == plan.tier and ac.get("target_c") == plan.target_c:
        return True, []
    weather = f", dışarısı {plan.outside_c:g} °C" if plan.outside_c is not None else ", hava durumu bilinmiyor"
    exam = "sınav, " if lesson.is_exam else ""
    reason = (
        f"ön soğutma: {lesson.starts_at.astimezone(ISTANBUL):%H:%M} {lesson.title} "
        f"({exam}{plan.minutes:.0f} dk önce{weather})"
    )
    payload = {"on": True, "tier": plan.tier, "target_c": plan.target_c}
    return True, [Action(room_id=state.room_id, device="ac", payload=payload, reason=reason)]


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
    message = f"{state.name or state.room_id} {_duration_text(elapsed)} boş. Işık ve klima açıksa kapatın."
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
    if not state.has_iot:
        return [] if state.count is None else _staff_task(state, settings, now)

    precooling, actions = _precool(state, settings, now)
    if state.count is None:
        return actions

    if _is_on(state.light) and _waited(_empty_for(state, state.light_on_since, now), settings["light_off_after_min"]):
        actions.append(_switch_off(state, "light", settings["light_off_after_min"]))

    if _is_on(state.ac) and not precooling:
        lesson_running = _lesson_running(state, now)
        lesson_start = state.lesson.starts_at if lesson_running and state.lesson else None
        if _waited(_empty_for(state, state.ac_on_since, now, lesson_start), settings["ac_off_after_min"]):
            actions.append(_switch_off(state, "ac", settings["ac_off_after_min"]))
        elif not (lesson_running and state.count == 0):
            actions.extend(_ac_tier(state, settings))
    return actions
