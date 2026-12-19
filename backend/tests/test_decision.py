"""Karar motoru saf fonksiyon testleri (K2-10): veritabanı, MQTT ve saat yok."""

from datetime import UTC, datetime, timedelta

import pytest

from app.engine.decision import Action, RoomState, decide
from app.settings_catalog import SETTINGS_CATALOG

NOW = datetime(2026, 12, 19, 10, 0, tzinfo=UTC)
TIERS = [
    {"min_pct": 0, "tier": 1, "target_c": 25},
    {"min_pct": 34, "tier": 2, "target_c": 24},
    {"min_pct": 67, "tier": 3, "target_c": 23},
]
SETTINGS = {
    "light_off_after_min": 10,
    "ac_off_after_min": 15,
    "task_after_min": 20,
    "ac_tiers": TIERS,
}


def state(**overrides) -> RoomState:
    """40 kişilik B204, 10 dakikadır boş; ışık açık, klima kapalı."""
    base = dict(
        room_id="B204",
        capacity=40,
        has_iot=True,
        count=0,
        empty_since=NOW - timedelta(minutes=10),
        light={"on": True},
        ac={"on": False, "tier": 1, "target_c": 25},
    )
    return RoomState(**{**base, **overrides})


def ac_on(tier=1, target_c=25):
    return {"on": True, "tier": tier, "target_c": target_c}


def devices(actions):
    return [(a.device, a.payload) for a in actions]


# --- Işık ---


def test_empty_long_enough_turns_light_off():
    assert decide(state(), SETTINGS, NOW) == [
        Action(room_id="B204", device="light", payload={"on": False}, reason="10 dakikadır boş")
    ]


def test_empty_not_long_enough_does_nothing():
    assert decide(state(empty_since=NOW - timedelta(minutes=9, seconds=59)), SETTINGS, NOW) == []


def test_light_wait_comes_from_settings():
    settings = {**SETTINGS, "light_off_after_min": 0.5}
    assert devices(decide(state(empty_since=NOW - timedelta(seconds=30)), settings, NOW)) == [
        ("light", {"on": False})
    ]
    assert decide(state(empty_since=NOW - timedelta(seconds=29)), settings, NOW) == []


def test_light_switched_on_in_empty_room_waits_again():
    """Kişi 1'in kapı 8 notu: uzun süredir boş sınıfta elle açılan ışık hemen geri kapanmamalı."""
    long_empty = state(empty_since=NOW - timedelta(hours=2), light_on_since=NOW - timedelta(seconds=5))
    assert decide(long_empty, SETTINGS, NOW) == []
    later = NOW + timedelta(minutes=10) - timedelta(seconds=5)
    assert devices(decide(long_empty, SETTINGS, later)) == [("light", {"on": False})]


def test_light_on_before_room_emptied_counts_from_empty_since():
    lit_all_day = state(light_on_since=NOW - timedelta(hours=5))
    assert devices(decide(lit_all_day, SETTINGS, NOW)) == [("light", {"on": False})]


def test_light_already_off_or_unknown_does_nothing():
    assert decide(state(light={"on": False}), SETTINGS, NOW) == []
    assert decide(state(light=None), SETTINGS, NOW) == []


def test_light_never_turned_on_automatically():
    assert decide(state(count=30, empty_since=None, light={"on": False}), SETTINGS, NOW) == []


# --- Klima: ayrı bekleme süresi ---


def test_light_and_ac_have_separate_waits():
    room = state(ac=ac_on(), empty_since=NOW - timedelta(minutes=12))
    # 12 dk: ışığın 10 dakikası doldu, klimanın 15 dakikası dolmadı.
    assert devices(decide(room, SETTINGS, NOW)) == [("light", {"on": False})]
    room = state(ac=ac_on(), light={"on": False}, empty_since=NOW - timedelta(minutes=15))
    assert decide(room, SETTINGS, NOW) == [
        Action(room_id="B204", device="ac", payload={"on": False}, reason="15 dakikadır boş")
    ]


def test_ac_can_turn_off_before_light():
    settings = {**SETTINGS, "light_off_after_min": 30, "ac_off_after_min": 5}
    room = state(ac=ac_on(), empty_since=NOW - timedelta(minutes=6))
    assert devices(decide(room, settings, NOW)) == [("ac", {"on": False})]


def test_both_turn_off_together_when_both_waits_passed():
    room = state(ac=ac_on(), empty_since=NOW - timedelta(minutes=20))
    assert devices(decide(room, SETTINGS, NOW)) == [("light", {"on": False}), ("ac", {"on": False})]


def test_ac_switched_on_in_empty_room_waits_again():
    room = state(ac=ac_on(), light={"on": False}, empty_since=NOW - timedelta(hours=1), ac_on_since=NOW)
    assert all(a.payload != {"on": False} for a in decide(room, SETTINGS, NOW))
    assert ("ac", {"on": False}) in devices(decide(room, SETTINGS, NOW + timedelta(minutes=15)))


# --- Klima: doluluk kademesi ---


@pytest.mark.parametrize(
    ("count", "tier", "target_c"),
    [
        (1, 1, 25),  # %2.5
        (13, 1, 25),  # %32.5
        (14, 2, 24),  # %35
        (26, 2, 24),  # %65
        (27, 3, 23),  # %67.5
        (40, 3, 23),  # %100
        (55, 3, 23),  # kapasite aşıldı
    ],
)
def test_ac_tier_follows_occupancy(count, tier, target_c):
    room = state(count=count, empty_since=None, ac=ac_on(tier=9, target_c=30))
    assert devices(decide(room, SETTINGS, NOW)) == [("ac", {"on": True, "tier": tier, "target_c": target_c})]


def test_ac_tier_reason_mentions_occupancy():
    room = state(count=20, empty_since=None, ac=ac_on())
    assert decide(room, SETTINGS, NOW)[0].reason == "doluluk %50 → kademe 2, 24 °C"


def test_ac_already_at_right_tier_gets_no_command():
    room = state(count=20, empty_since=None, ac=ac_on(tier=2, target_c=24.0))
    assert decide(room, SETTINGS, NOW) == []


def test_ac_target_change_alone_is_sent():
    room = state(count=20, empty_since=None, ac=ac_on(tier=2, target_c=22))
    assert devices(decide(room, SETTINGS, NOW)) == [("ac", {"on": True, "tier": 2, "target_c": 24.0})]


def test_tiers_come_from_settings():
    settings = {**SETTINGS, "ac_tiers": [{"min_pct": 0, "tier": 2, "target_c": 26}, {"min_pct": 50, "tier": 4, "target_c": 21}]}
    room = state(count=20, empty_since=None, ac=ac_on())
    assert devices(decide(room, settings, NOW)) == [("ac", {"on": True, "tier": 4, "target_c": 21})]


def test_empty_room_drops_to_lowest_tier_while_waiting():
    room = state(ac=ac_on(tier=3, target_c=23), light={"on": False}, empty_since=NOW - timedelta(minutes=2))
    assert devices(decide(room, SETTINGS, NOW)) == [("ac", {"on": True, "tier": 1, "target_c": 25})]


def test_ac_off_is_not_turned_on_by_occupancy():
    room = state(count=35, empty_since=None, ac={"on": False, "tier": 1, "target_c": 25})
    assert decide(room, SETTINGS, NOW) == []


def test_ac_with_unknown_state_gets_no_command():
    assert decide(state(count=20, empty_since=None, ac=None, light=None), SETTINGS, NOW) == []


# --- Sayı bilinmiyor ---


def test_unknown_count_does_nothing():
    room = state(count=None, empty_since=None, ac=ac_on(tier=3))
    assert decide(room, SETTINGS, NOW) == []


def test_unknown_count_gives_no_task():
    room = state(has_iot=False, light=None, ac=None, count=None, empty_since=None)
    assert decide(room, SETTINGS, NOW) == []


def test_occupied_room_keeps_devices_on():
    room = state(count=3, empty_since=None, ac=ac_on())
    assert all(a.payload.get("on") is not False for a in decide(room, SETTINGS, NOW))


# --- IoT'siz sınıf: görevliye görev ---


def no_iot(**overrides) -> RoomState:
    base = dict(room_id="C302", capacity=30, has_iot=False, light=None, ac=None, empty_since=NOW - timedelta(minutes=25))
    return state(**{**base, **overrides})


def test_room_without_iot_gets_task_not_device_command():
    assert decide(no_iot(), SETTINGS, NOW) == [
        Action(
            room_id="C302",
            device="task",
            payload={"message": "C302 25 dakikadır boş. Işık ve klima açıksa kapatın."},
            reason="IoT yok, sınıf boş",
        )
    ]


def test_task_waits_for_task_after_min():
    assert decide(no_iot(empty_since=NOW - timedelta(minutes=19)), SETTINGS, NOW) == []
    settings = {**SETTINGS, "task_after_min": 0.1}
    [action] = decide(no_iot(empty_since=NOW - timedelta(seconds=7)), settings, NOW)
    assert action.payload["message"] == "C302 7 saniyedir boş. Işık ve klima açıksa kapatın."


def test_no_second_task_while_one_is_open():
    assert decide(no_iot(has_open_task=True, last_task_at=NOW - timedelta(hours=3)), SETTINGS, NOW) == []


def test_no_new_task_in_same_empty_period_after_done():
    done_this_period = no_iot(last_task_at=NOW - timedelta(minutes=5))
    assert decide(done_this_period, SETTINGS, NOW) == []


def test_new_empty_period_gets_new_task():
    done_last_period = no_iot(last_task_at=NOW - timedelta(minutes=40))
    assert [a.device for a in decide(done_last_period, SETTINGS, NOW)] == ["task"]


def test_occupied_room_without_iot_gets_no_task():
    assert decide(no_iot(count=12, empty_since=None), SETTINGS, NOW) == []


# --- Saflık ---


def test_same_input_same_output_and_input_untouched():
    room = state(ac=ac_on(), empty_since=NOW - timedelta(minutes=20))
    settings = {**SETTINGS, "ac_tiers": [dict(b) for b in TIERS]}
    first = decide(room, settings, NOW)
    assert decide(room, settings, NOW) == first
    assert settings["ac_tiers"] == TIERS
    assert room.ac == ac_on()


def test_default_settings_are_valid_engine_input():
    defaults = {key: spec.default for key, spec in SETTINGS_CATALOG.items()}
    assert decide(state(ac=ac_on()), defaults, NOW)  # varsayılanlarla da çalışır


# --- Ön soğutma (K2-12) ---

from app.engine.decision import Lesson  # noqa: E402

PRECOOL_SETTINGS = {**{k: s.default for k, s in SETTINGS_CATALOG.items()}, **SETTINGS}


def lesson(starts_in_min=20, length_min=110, expected=30, is_exam=False):
    starts = NOW + timedelta(minutes=starts_in_min)
    return Lesson(title="Final", starts_at=starts, ends_at=starts + timedelta(minutes=length_min), expected_count=expected, is_exam=is_exam)


def precool_state(**overrides):
    # Sınıf saatlerdir boş, ışık ve klima kapalı; 40 kişilik sınıfa 30 kişi (%75) bekleniyor.
    base = dict(empty_since=NOW - timedelta(hours=3), light={"on": False}, ac={"on": False, "tier": 1, "target_c": 25})
    return state(**{**base, **overrides})


def test_precool_turns_ac_on_inside_window():
    # 31 °C: 10 temel + 20 sıcaklık + 7.5 doluluk = 37.5 dk; ders 20 dk sonra → pencerede.
    room = precool_state(lesson=lesson(starts_in_min=20), outside_c=31)
    [action] = decide(room, PRECOOL_SETTINGS, NOW)
    assert (action.device, action.payload) == ("ac", {"on": True, "tier": 3, "target_c": 23.0})
    assert action.reason == "ön soğutma: 13:20 Final (38 dk önce, dışarısı 31 °C)"


def test_precool_waits_until_window():
    room = precool_state(lesson=lesson(starts_in_min=40), outside_c=31)  # 37.5 dk'lık pencere henüz başlamadı
    assert decide(room, PRECOOL_SETTINGS, NOW) == []


def test_hotter_weather_starts_earlier():
    room = precool_state(lesson=lesson(starts_in_min=40), outside_c=36)  # 10 + 30 + 7.5 = 47.5 → 45
    assert [a.device for a in decide(room, PRECOOL_SETTINGS, NOW)] == ["ac"]


def test_exam_starts_earlier():
    room = precool_state(lesson=lesson(starts_in_min=50, is_exam=True), outside_c=31)  # 37.5 × 1.5 = 56.25
    [action] = decide(room, PRECOOL_SETTINGS, NOW)
    assert "sınav" in action.reason


def test_precool_works_without_camera_and_ignores_empty_room():
    """Ders öncesi kamera kapalı olabilir; boş sınıf kuralı ön soğutmayı kapatmaz."""
    unknown = precool_state(count=None, empty_since=None, lesson=lesson(), outside_c=31)
    assert [a.payload["on"] for a in decide(unknown, PRECOOL_SETTINGS, NOW)] == [True]
    already_on = precool_state(ac={"on": True, "tier": 3, "target_c": 23}, ac_on_since=NOW - timedelta(minutes=30), lesson=lesson(), outside_c=31)
    assert decide(already_on, PRECOOL_SETTINGS, NOW) == []


def test_precool_unknown_weather_still_runs_with_base_time():
    room = precool_state(lesson=lesson(starts_in_min=15), outside_c=None)  # 10 + 7.5 = 17.5 dk
    [action] = decide(room, PRECOOL_SETTINGS, NOW)
    assert "hava durumu bilinmiyor" in action.reason


def test_no_precool_for_room_without_iot():
    room = no_iot(lesson=lesson(), outside_c=31, count=None, empty_since=None)
    assert decide(room, PRECOOL_SETTINGS, NOW) == []


def test_ac_stays_on_at_lesson_start_until_wait_passes():
    """Ön soğutmayla açılan klima, öğrenciler gelmeden dersin ilk dakikasında kapanmamalı."""
    running = lesson(starts_in_min=-1)
    room = precool_state(ac={"on": True, "tier": 3, "target_c": 23}, ac_on_since=NOW - timedelta(minutes=40), lesson=running, outside_c=31)
    assert decide(room, PRECOOL_SETTINGS, NOW) == []  # kademe de düşmez
    later = NOW + timedelta(minutes=14)
    assert ("ac", {"on": False}) in devices(decide(room, PRECOOL_SETTINGS, later + timedelta(minutes=1)))


def test_lesson_with_students_uses_occupancy_tiers():
    running = lesson(starts_in_min=-10)
    room = precool_state(count=10, empty_since=None, ac={"on": True, "tier": 3, "target_c": 23}, lesson=running)
    assert devices(decide(room, PRECOOL_SETTINGS, NOW)) == [("ac", {"on": True, "tier": 1, "target_c": 25})]
