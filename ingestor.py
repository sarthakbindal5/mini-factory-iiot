import json
import os
import queue
import time

import paho.mqtt.client as mqtt
import psycopg

DB_URL = os.getenv("DB_URL", "postgresql://postgres:factory@localhost:5432/factory")
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
inbox = queue.Queue()


def on_connect(client, userdata, flags, reason_code, properties):
    client.subscribe("plant/#", qos=1)
    print("Ingestor subscribed to plant/#")


def on_message(client, userdata, msg):
    _, line, machine, tag = msg.topic.split("/")      # plant/line1/cnc1/Temperature
    data = json.loads(msg.payload)
    inbox.put((data["ts"], line, machine, tag, data["value"]))


def main():
    conn = psycopg.connect(DB_URL, autocommit=True)
    mq = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="ingestor")
    mq.on_connect = on_connect
    mq.on_message = on_message
    mq.connect(MQTT_HOST, 1883)
    mq.loop_start()

    while True:
        time.sleep(1)                                    # write in 1-second batches
        rows = []
        while not inbox.empty():
            rows.append(inbox.get())
        if not rows:
            continue
        numbers = [r for r in rows if isinstance(r[4], (int, float))]
        texts = [r for r in rows if isinstance(r[4], str)]
        with conn.cursor() as cur:
            cur.executemany(
                "INSERT INTO telemetry (time, line, machine, tag, value) "
                "VALUES (to_timestamp(%s), %s, %s, %s, %s)", numbers)
            cur.executemany(
                "INSERT INTO events (time, line, machine, tag, value) "
                "VALUES (to_timestamp(%s), %s, %s, %s, %s)", texts)
        print(f"wrote {len(numbers)} readings, {len(texts)} events", flush=True)


if __name__ == "__main__":
    main()