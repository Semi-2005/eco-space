"""Karar motoru saf fonksiyon testleri: veritabanı, MQTT ve saat yok."""

from datetime import UTC, datetime, timedelta

from app.engine.decision import Action, RoomState, decide

NOW = datetime(2026, 12, 19, 10, 0, tzinfo=UTC)
SETTINGS = {"light_off_after_min": 10}


def state(**overrides) -> RoomState:
    base = dict(
        room_id="B204",
        has_iot=True,
        count=0,
        empty_since=NOW - timedelta(minutes=10),
        light={"on": True},
        ac={"on": True, "tier": 2, "target_c": 24},
    )
    return RoomState(**{**base, **overrides})


def test_empty_long_enough_turns_light_off():
    assert decide(state(), SETTINGS, NOW) == [
        Action(room_id="B204", device="light", payload={"on": False}, reason="10 dakikadır boş")
    ]


def test_empty_not_long_enough_does_nothing():
    assert decide(state(empty_since=NOW - timedelta(minutes=9, seconds=59)), SETTINGS, NOW) == []


def test_wait_comes_from_settings():
    assert decide(state(empty_since=NOW - timedelta(seconds=30)), {"light_off_after_min": 0.5}, NOW) != []
    assert decide(state(empty_since=NOW - timedelta(seconds=29)), {"light_off_after_min": 0.5}, NOW) == []


def test_occupied_room_does_nothing():
    assert decide(state(count=3, empty_since=None), SETTINGS, NOW) == []


def test_unknown_count_does_nothing():
    assert decide(state(count=None, empty_since=None), SETTINGS, NOW) == []


def test_light_already_off_or_unknown_does_nothing():
    assert decide(state(light={"on": False}), SETTINGS, NOW) == []
    assert decide(state(light=None), SETTINGS, NOW) == []


def test_room_without_iot_gets_no_device_command():
    assert decide(state(has_iot=False), SETTINGS, NOW) == []
