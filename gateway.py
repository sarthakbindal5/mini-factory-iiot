import asyncio
import json
import os
import time

import paho.mqtt.client as mqtt
from asyncua import Client

OPC_URL = os.getenv("OPC_URL", "opc.tcp://localhost:4840/factory/")
MQTT_HOST = os.getenv("MQTT_HOST", "localhost")
NAMESPACE = "urn:minifactory"
TAGS = ["Temperature", "SpindleRPM", "PartCount", "State", "Alarm"]


class ChangeHandler:
    """asyncua calls datachange_notification every time a subscribed tag changes."""

    def __init__(self, mq, lookup):
        self.mq = mq
        self.lookup = lookup      # NodeId -> (machine, tag)
        self.sent = 0

    def datachange_notification(self, node, val, data):
        machine, tag = self.lookup[node.nodeid]
        topic = f"plant/line1/{machine}/{tag}"
        payload = json.dumps({"ts": time.time(), "value": val})
        retain = tag in ("State", "Alarm")      # new subscribers get the latest state at once
        self.mq.publish(topic, payload, qos=1, retain=retain)
        self.sent += 1


async def main():
    mq = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="edge-gateway")
    mq.connect(MQTT_HOST, 1883)
    mq.loop_start()

    async with Client(OPC_URL) as client:
        idx = await client.get_namespace_index(NAMESPACE)
        line = await client.nodes.objects.get_child([f"{idx}:Line1"])

        lookup, watch = {}, []
        for machine in await line.get_children():
            mname = (await machine.read_browse_name()).Name
            for tag in TAGS:
                node = await machine.get_child([f"{idx}:{tag}"])
                lookup[node.nodeid] = (mname, tag)
                watch.append(node)

        handler = ChangeHandler(mq, lookup)
        sub = await client.create_subscription(500, handler)   # 500 ms publishing interval
        await sub.subscribe_data_change(watch)
        print(f"Gateway watching {len(watch)} tags, publishing to mqtt://{MQTT_HOST}:1883")

        while True:
            await asyncio.sleep(10)
            print(f"{handler.sent / 10:.1f} msgs/sec")
            handler.sent = 0


if __name__ == "__main__":
    asyncio.run(main())