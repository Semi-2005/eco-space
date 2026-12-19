import json

import pytest

from sim import Simulator, apply_command, initial_state, parse_command_topic


def test_initial_states():
    assert initial_state("light", True) == {"on": True}
    assert initial_state("ac", False) == {"on": False, "tier": 2, "target_c": 24}


def test_apply_command_merges_fields():
    ac = initial_state("ac", True)
    assert apply_command("ac", ac, {"tier": 3}) == {"on": True, "tier": 3, "target_c": 24}
    assert apply_command("ac", ac, {"on": False, "target_c": 22.5}) == {"on": False, "tier": 2, "target_c": 22.5}
    assert apply_command("light", {"on": True}, {"on": False}) == {"on": False}


@pytest.mark.parametrize(
    "kind, command",
    [
        ("light", {}),
        ("light", ["on"]),
        ("light", {"on": "yes"}),
        ("light", {"tier": 2}),
        ("ac", {"tier": -1}),
        ("ac", {"tier": True}),
        ("ac", {"target_c": 50}),
        ("ac", {"color": "red"}),
    ],
)
def test_apply_command_rejects_invalid(kind, command):
    with pytest.raises(ValueError):
        apply_command(kind, initial_state(kind, True), command)


def test_parse_command_topic():
    assert parse_command_topic("smartclass/B204/light/set") == ("B204", "light")
    assert parse_command_topic("smartclass/B204/light/state") is None
    assert parse_command_topic("smartclass/B204/heater/set") is None


class RecordingSimulator(Simulator):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.published = []

    def publish_state(self, room, kind):
        self.published.append((room, kind, dict(self.states[(room, kind)])))


def test_handle_command_updates_and_publishes_state():
    sim = RecordingSimulator(["B204"], initial_on=True)
    assert sim.handle_command("smartclass/B204/light/set", json.dumps({"on": False}).encode())
    assert sim.states[("B204", "light")] == {"on": False}
    assert sim.published == [("B204", "light", {"on": False})]


def test_handle_command_ignores_unknown_room_and_bad_json():
    sim = RecordingSimulator(["B204"], initial_on=True)
    assert not sim.handle_command("smartclass/C302/light/set", b'{"on": false}')
    assert not sim.handle_command("smartclass/B204/light/set", b"not json")
    assert sim.states[("B204", "light")] == {"on": True}
    assert sim.published == []
