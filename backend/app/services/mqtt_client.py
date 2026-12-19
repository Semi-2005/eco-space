"""MQTT istemcisi (docs/contracts.md, 3. sözleşme).

Backend cihazlara `smartclass/<sınıf>/<light|ac>/set` konusundan komut
gönderir ve `smartclass/+/+/state` konusunu dinleyerek cihazların bildirdiği
durumu veritabanına yazar. Broker kapalıysa backend yine çalışır; paho arka
planda yeniden bağlanmayı dener.

Bağlantı sessizce ölürse (uyku, Wi-Fi geçişi) TCP bunu dakikalarca bildirmez;
kısa keepalive sayesinde en geç yaklaşık 20 saniyede fark edilir.
"""

import json
import logging
from collections.abc import Callable
from typing import Any

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

logger = logging.getLogger("uvicorn.error")

STATE_TOPIC = "smartclass/+/+/state"
DEVICE_KINDS = ("light", "ac")
KEEPALIVE_SEC = 10  # yanıt gelmezse bağlantı en geç iki katı sürede kopmuş sayılır


def command_topic(room_id: str, kind: str) -> str:
    return f"smartclass/{room_id}/{kind}/set"


def parse_state_topic(topic: str) -> tuple[str, str] | None:
    parts = topic.split("/")
    if len(parts) == 4 and parts[0] == "smartclass" and parts[3] == "state" and parts[2] in DEVICE_KINDS:
        return parts[1], parts[2]
    return None


StateHandler = Callable[[str, str, dict[str, Any]], None]


class MqttBridge:
    def __init__(self, host: str, port: int, on_state: StateHandler) -> None:
        self._host = host
        self._port = port
        self._on_state = on_state
        self._client = mqtt.Client(callback_api_version=CallbackAPIVersion.VERSION2, client_id="smartclass-backend")
        self._client.on_connect = self._handle_connect
        self._client.on_disconnect = self._handle_disconnect
        self._client.on_message = self._handle_message
        self._client.reconnect_delay_set(min_delay=1, max_delay=10)

    @property
    def connected(self) -> bool:
        return self._client.is_connected()

    def start(self) -> None:
        self._client.connect_async(self._host, self._port, keepalive=KEEPALIVE_SEC)
        self._client.loop_start()

    def stop(self) -> None:
        self._client.disconnect()
        self._client.loop_stop()

    def publish_command(self, room_id: str, kind: str, payload: dict[str, Any]) -> bool:
        """Komutu gönderir; broker bağlı değilse False döner."""
        if not self.connected:
            return False
        # Komutlar retained değil (sözleşme): eski bir komut sonradan bağlanan cihaza gitmesin.
        # Aynı nedenle QoS 0: QoS 1'de paho, kopukken verilen komutu bağlantı dönünce yeniden
        # gönderir ve dakikalar önceki "kapat" uygulanır. Kaybolan komutu karar döngüsü yineler.
        info = self._client.publish(command_topic(room_id, kind), json.dumps(payload), qos=0, retain=False)
        return info.rc == mqtt.MQTT_ERR_SUCCESS

    def _handle_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code.is_failure:
            logger.warning("MQTT bağlantısı reddedildi: %s", reason_code)
            return
        logger.info("MQTT broker'a bağlandı: %s:%s", self._host, self._port)
        client.subscribe(STATE_TOPIC, qos=1)

    def _handle_disconnect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code != 0:
            logger.warning("MQTT bağlantısı koptu (%s); yeniden denenecek", reason_code)

    def _handle_message(self, client, userdata, message: mqtt.MQTTMessage) -> None:
        parsed = parse_state_topic(message.topic)
        if parsed is None:
            return
        try:
            payload = json.loads(message.payload)
        except (UnicodeDecodeError, json.JSONDecodeError):
            logger.warning("Geçersiz durum mesajı (%s): JSON değil", message.topic)
            return
        if not isinstance(payload, dict):
            logger.warning("Geçersiz durum mesajı (%s): nesne değil", message.topic)
            return
        try:
            self._on_state(parsed[0], parsed[1], payload)
        except Exception:
            # paho'nun döngüsü düşmesin; hata loglanır, sonraki mesajlar işlenir.
            logger.exception("Durum mesajı işlenemedi (%s)", message.topic)
