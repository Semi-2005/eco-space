"""Sanal ışık/klima cihazları (MQTT, docs/contracts.md 3. sözleşme).

Her sınıf için bir ışık ve bir klima taklit eder. `smartclass/<sınıf>/<light|ac>/set`
komutlarını dinler, komutu uygular ve yeni durumu
`smartclass/<sınıf>/<light|ac>/state` konusuna retained yayınlar. Gerçek cihaza
geçişte yalnızca bu dosyanın yerine röle/akıllı priz köprüsü gelir.

Kullanım (repo kökünden):
    python simulator/sim.py                      # B204, B205, A101; cihazlar açık başlar
    python simulator/sim.py --rooms B204 --initial off
    python simulator/sim.py --host 127.0.0.1 --port 1883

IoT'si olmayan sınıflar (demoda C302) burada yer almaz.
"""

import argparse
import json
import logging
import os
from typing import Any

import paho.mqtt.client as mqtt
from paho.mqtt.enums import CallbackAPIVersion

logger = logging.getLogger("sim")

DEFAULT_ROOMS = ["B204", "B205", "A101"]
DEVICE_KINDS = ("light", "ac")
COMMAND_TOPIC = "smartclass/+/+/set"
KEEPALIVE_SEC = 10  # sessizce ölen bağlantı en geç yaklaşık 20 saniyede fark edilir

# Komutta yalnızca bu alanlar kabul edilir; eksik alan mevcut değerini korur.
_ALLOWED_FIELDS = {"light": {"on"}, "ac": {"on", "tier", "target_c"}}


def initial_state(kind: str, on: bool) -> dict[str, Any]:
    if kind == "light":
        return {"on": on}
    return {"on": on, "tier": 2, "target_c": 24}


def apply_command(kind: str, current: dict[str, Any], command: Any) -> dict[str, Any]:
    """Komutu doğrular ve yeni durumu döndürür; geçersizse ValueError."""
    if not isinstance(command, dict) or not command:
        raise ValueError("komut boş olmayan bir JSON nesnesi olmalı")
    unknown = set(command) - _ALLOWED_FIELDS[kind]
    if unknown:
        raise ValueError(f"bilinmeyen alan: {', '.join(sorted(unknown))}")
    if "on" in command and not isinstance(command["on"], bool):
        raise ValueError("'on' true/false olmalı")
    if "tier" in command and (isinstance(command["tier"], bool) or not isinstance(command["tier"], int) or command["tier"] < 0):
        raise ValueError("'tier' 0 veya daha büyük tam sayı olmalı")
    if "target_c" in command and (
        isinstance(command["target_c"], bool) or not isinstance(command["target_c"], int | float) or not 10 <= command["target_c"] <= 35
    ):
        raise ValueError("'target_c' 10–35 arasında bir sayı olmalı")
    return {**current, **command}


def parse_command_topic(topic: str) -> tuple[str, str] | None:
    parts = topic.split("/")
    if len(parts) == 4 and parts[0] == "smartclass" and parts[3] == "set" and parts[2] in DEVICE_KINDS:
        return parts[1], parts[2]
    return None


def describe(kind: str, state: dict[str, Any]) -> str:
    name = "ışık" if kind == "light" else "klima"
    if not state["on"]:
        return f"{name} kapalı"
    if kind == "ac":
        return f"{name} açık, kademe {state['tier']}, {state['target_c']} °C"
    return f"{name} açık"


class Simulator:
    def __init__(self, rooms: list[str], initial_on: bool) -> None:
        self.states: dict[tuple[str, str], dict[str, Any]] = {
            (room, kind): initial_state(kind, initial_on) for room in rooms for kind in DEVICE_KINDS
        }
        self.client = mqtt.Client(callback_api_version=CallbackAPIVersion.VERSION2, client_id="smartclass-sim")
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.reconnect_delay_set(min_delay=1, max_delay=10)

    def publish_state(self, room: str, kind: str) -> None:
        topic = f"smartclass/{room}/{kind}/state"
        self.client.publish(topic, json.dumps(self.states[(room, kind)]), qos=1, retain=True)

    def handle_command(self, topic: str, raw: bytes) -> bool:
        """Bir komutu işler; durum değiştiyse ya da yeniden bildirildiyse True."""
        parsed = parse_command_topic(topic)
        if parsed is None or parsed not in self.states:
            return False
        room, kind = parsed
        try:
            command = json.loads(raw)
            new_state = apply_command(kind, self.states[parsed], command)
        except (UnicodeDecodeError, json.JSONDecodeError, ValueError) as exc:
            logger.warning("%s: geçersiz komut yok sayıldı (%s)", topic, exc)
            return False
        old = self.states[parsed]
        self.states[parsed] = new_state
        if new_state != old:
            logger.info("%s %s → %s", room, describe(kind, old), describe(kind, new_state))
        # Değişmese de durum yeniden yayınlanır: komutu gönderen, cihazın cevap verdiğini görür.
        self.publish_state(room, kind)
        return True

    def _on_connect(self, client, userdata, flags, reason_code, properties) -> None:
        if reason_code.is_failure:
            logger.error("Broker bağlantıyı reddetti: %s", reason_code)
            return
        client.subscribe(COMMAND_TOPIC, qos=1)
        # Bağlanınca (ve yeniden bağlanınca) tüm cihazlar durumunu bildirir.
        for room, kind in self.states:
            self.publish_state(room, kind)
        rooms = sorted({room for room, _ in self.states})
        logger.info("Bağlandı; %d cihaz hazır (%s)", len(self.states), ", ".join(rooms))

    def _on_message(self, client, userdata, message: mqtt.MQTTMessage) -> None:
        self.handle_command(message.topic, message.payload)

    def run(self, host: str, port: int) -> None:
        self.client.connect_async(host, port, keepalive=KEEPALIVE_SEC)
        self.client.loop_forever(retry_first_connection=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="smartclass sanal cihaz simülatörü")
    parser.add_argument("--host", default=os.environ.get("MQTT_HOST", "localhost"))
    parser.add_argument("--port", type=int, default=int(os.environ.get("MQTT_PORT", "1883")))
    parser.add_argument("--rooms", default=",".join(DEFAULT_ROOMS), help="virgülle ayrılmış sınıf kodları")
    parser.add_argument("--initial", choices=["on", "off"], default="on", help="cihazların başlangıç durumu")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    rooms = [room.strip() for room in args.rooms.split(",") if room.strip()]
    simulator = Simulator(rooms, initial_on=args.initial == "on")
    logger.info("Broker: %s:%s", args.host, args.port)
    try:
        simulator.run(args.host, args.port)
    except KeyboardInterrupt:
        logger.info("Durduruldu")


if __name__ == "__main__":
    main()
