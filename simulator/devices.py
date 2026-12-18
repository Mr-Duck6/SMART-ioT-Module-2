
import os
import json
import time
import math
import random
import argparse

import paho.mqtt.client as mqtt


HOST = os.getenv("MQTT_HOST", "localhost")
PORT = int(os.getenv("MQTT_PORT", "8883"))
CA = os.getenv("MQTT_CA", "/certs/ca.crt")
SCENARIO = os.getenv("SCENARIO", "normal")

parser = argparse.ArgumentParser()
parser.add_argument(
    "--scenario",
    default=SCENARIO,
    choices=["normal", "overheat", "door_open", "power_loss", "anomaly", "gps_arrival"]
)
args, _ = parser.parse_known_args()
scenario = args.scenario


# Основний MQTT-клієнт симулятора
client = mqtt.Client(
    mqtt.CallbackAPIVersion.VERSION2,
    client_id="cold-storage-simulator"
)
client.tls_set(ca_certs=CA)
client.reconnect_delay_set(1, 15)


rooms = ["chamber1", "chamber2", "chamber3"]

temps = {
    "chamber1": 4.2,
    "chamber2": 5.0,
    "chamber3": 3.8
}

doors = {room: False for room in rooms}
power = True
compressors = {room: True for room in rooms}


def pub(topic, payload, retain=False, qos=1):
    client.publish(
        topic,
        json.dumps(payload),
        qos=qos,
        retain=retain
    )


def status(device, online):
    pub(
        f"cold/warehouse/{device}/status",
        {
            "state": "online" if online else "offline",
            "ts": int(time.time())
        },
        retain=True
    )


def on_connect(c, userdata, flags, reason_code, properties):
    if reason_code == 0:
        devices = [
            "chamber1",
            "chamber2",
            "chamber3",
            "door_chamber1",
            "door_chamber2",
            "door_chamber3",
            "power",
            "compressor_chamber1",
            "compressor_chamber2",
            "compressor_chamber3",
            "buzzer",
            "gps"
        ]

        for device in devices:
            status(device, True)

        for room in rooms:
            c.subscribe(
                f"cold/warehouse/compressor_{room}/set",
                qos=1
            )

        c.subscribe("cold/warehouse/buzzer/set", qos=1)


def on_message(c, userdata, msg):
    try:
        data = json.loads(msg.payload)
    except Exception:
        return

    if msg.topic.endswith("/set"):
        device = msg.topic.split("/")[-2]
        state = str(data.get("state", "OFF")).upper()

        if device.startswith("compressor_"):
            room = device.replace("compressor_", "")

            if room in compressors:
                compressors[room] = state == "ON"

            pub(
                f"cold/warehouse/{device}/state",
                {
                    "state": state,
                    "ts": int(time.time())
                },
                retain=True
            )

        elif device == "buzzer":
            pub(
                "cold/warehouse/buzzer/state",
                {
                    "state": state,
                    "ts": int(time.time())
                },
                retain=True
            )


client.on_connect = on_connect
client.on_message = on_message

client.connect(HOST, PORT, 60)
client.loop_start()


# Окремий MQTT-клієнт для кожного логічного пристрою.
device_clients = []

devices = [
    "chamber1",
    "chamber2",
    "chamber3",
    "door_chamber1",
    "door_chamber2",
    "door_chamber3",
    "power",
    "compressor_chamber1",
    "compressor_chamber2",
    "compressor_chamber3",
    "buzzer",
    "gps"
]

for dev in devices:
    dc = mqtt.Client(
        mqtt.CallbackAPIVersion.VERSION2,
        client_id="cold-" + dev
    )

    dc.tls_set(ca_certs=CA)

    dc.will_set(
        f"cold/warehouse/{dev}/status",
        json.dumps({
            "state": "offline",
            "ts": int(time.time())
        }),
        qos=1,
        retain=True
    )

    dc.connect(HOST, PORT, 60)
    dc.loop_start()

    dc.publish(
        f"cold/warehouse/{dev}/status",
        json.dumps({
            "state": "online",
            "ts": int(time.time())
        }),
        qos=1,
        retain=True
    )

    device_clients.append(dc)


time.sleep(2)

gps_points = [
    (50.4501, 30.5234),
    (50.4510, 30.5250),
    (50.4522, 30.5272),
    (50.4540, 30.5290),
    (50.4555, 30.5310)
]

gps_i = 0


try:
    tick = 0

    while True:
        tick += 1
        now = int(time.time())

        # Живлення
        power = not (
            scenario == "power_loss" and tick > 8
        )

        pub(
            "cold/warehouse/power/telemetry",
            {
                "value": 1 if power else 0,
                "unit": "bool",
                "ts": now
            }
        )

        pub(
            "cold/warehouse/power/status",
            {
                "state": "online",
                "ts": now
            },
            retain=True
        )

        # Дані трьох холодильних камер
        for i, room in enumerate(rooms):
            base = [4.2, 5.0, 3.8][i]

            drift = (
                tick * 0.13
                if scenario in ("overheat", "anomaly")
                and room == "chamber1"
                else 0
            )

            noise = random.uniform(-0.07, 0.07)

            value = (
                base
                + 0.12 * math.sin(tick / 9 + i)
                + noise
                + drift
            )

            if (
                scenario == "overheat"
                and room == "chamber1"
                and tick > 10
            ):
                value += 0.55

            if (
                scenario == "anomaly"
                and room == "chamber1"
                and tick == 15
            ):
                value += 4.8

            temps[room] = value

            pub(
                f"cold/warehouse/{room}/telemetry",
                {
                    "value": round(value, 2),
                    "unit": "C",
                    "ts": now
                }
            )

            pub(
                f"cold/warehouse/{room}/status",
                {
                    "state": "online",
                    "ts": now
                },
                retain=True
            )

            # Датчики дверей
            door_open = (
                scenario == "door_open"
                and room == "chamber1"
                and tick > 5
            )

            doors[room] = door_open

            pub(
                f"cold/warehouse/door_{room}/telemetry",
                {
                    "value": 1 if door_open else 0,
                    "unit": "bool",
                    "ts": now
                }
            )

            pub(
                f"cold/warehouse/door_{room}/status",
                {
                    "state": "online",
                    "ts": now
                },
                retain=True
            )

            # Потужність компресорів
            compressor_on = compressors[room] and power

            compressor_power = (
                round(420 + 25 * math.sin(tick / 6), 1)
                if compressor_on
                else 0
            )

            pub(
                f"cold/warehouse/compressor_{room}/telemetry",
                {
                    "value": compressor_power,
                    "unit": "W",
                    "ts": now
                }
            )

            pub(
                f"cold/warehouse/compressor_{room}/state",
                {
                    "state": "ON" if compressor_on else "OFF",
                    "ts": now
                },
                retain=True
            )

            pub(
                f"cold/warehouse/compressor_{room}/status",
                {
                    "state": "online",
                    "ts": now
                },
                retain=True
            )

        # GPS-трекер
        pub(
            "cold/warehouse/gps/telemetry",
            {
                "lat": gps_points[gps_i][0],
                "lon": gps_points[gps_i][1],
                "speed_kmh": 28 if gps_i < 4 else 0,
                "ts": now
            }
        )

        pub(
            "cold/warehouse/gps/status",
            {
                "state": "online",
                "ts": now
            },
            retain=True
        )

        if scenario == "gps_arrival":
            gps_i = min(gps_i + 1, len(gps_points) - 1)
        else:
            gps_i = (gps_i + 1) % len(gps_points)

        time.sleep(5)


except KeyboardInterrupt:
    pass


finally:
    for device in devices:
        status(device, False)

    for dc in device_clients:
        dc.loop_stop()
        dc.disconnect()

    client.loop_stop()
    client.disconnect()
