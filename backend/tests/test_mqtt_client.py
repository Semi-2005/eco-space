"""MQTT köprüsü (K2-15): kopan bağlantı çabuk fark edilir, eski komut sonradan gitmez."""

from types import SimpleNamespace

import paho.mqtt.client as mqtt

from app.services import mqtt_client
from app.services.mqtt_client import MqttBridge


class FakeClient:
    def __init__(self, connected=True):
        self.connected = connected
        self.published = []
        self.connect_args = None

    def is_connected(self):
        return self.connected

    def connect_async(self, host, port, keepalive=60):
        self.connect_args = (host, port, keepalive)

    def loop_start(self):
        pass

    def publish(self, topic, payload, qos, retain):
        self.published.append((topic, payload, qos, retain))
        return SimpleNamespace(rc=mqtt.MQTT_ERR_SUCCESS)


def bridge(client):
    result = MqttBridge("broker", 1883, on_state=lambda *args: None)
    result._client = client
    return result


def test_short_keepalive_detects_silent_disconnects():
    client = FakeClient()
    bridge(client).start()
    assert client.connect_args == ("broker", 1883, mqtt_client.KEEPALIVE_SEC)
    assert mqtt_client.KEEPALIVE_SEC <= 15


def test_commands_are_never_queued_for_later():
    client = FakeClient()
    assert bridge(client).publish_command("B204", "light", {"on": False}) is True
    assert client.published == [("smartclass/B204/light/set", '{"on": false}', 0, False)]


def test_command_fails_while_disconnected():
    client = FakeClient(connected=False)
    assert bridge(client).publish_command("B204", "light", {"on": False}) is False
    assert client.published == []
