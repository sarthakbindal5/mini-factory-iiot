import asyncio
import logging
import os

from asyncua import Server, ua

from sim import Machine

NAMESPACE = "urn:minifactory"
N_MACHINES = int(os.getenv("N_MACHINES", "3"))


async def main():
    server = Server()
    await server.init()
    server.set_endpoint("opc.tcp://0.0.0.0:4840/factory/")
    server.set_server_name("Mini Factory OPC UA Server")
    idx = await server.register_namespace(NAMESPACE)

    line = await server.nodes.objects.add_object(idx, "Line1")
    machines, nodes = {}, {}
    for i in range(1, N_MACHINES + 1):
        name = f"cnc{i}"
        machines[name] = Machine(name)
        obj = await line.add_object(idx, name)
        nodes[name] = {
            "Temperature": await obj.add_variable(idx, "Temperature", 0.0),
            "SpindleRPM": await obj.add_variable(idx, "SpindleRPM", 0.0),
            "PartCount": await obj.add_variable(idx, "PartCount", 0, ua.VariantType.Int64),
            "State": await obj.add_variable(idx, "State", "RUNNING"),
            "Alarm": await obj.add_variable(idx, "Alarm", ""),
            "FaultMode": await obj.add_variable(idx, "FaultMode", "none"),
        }
        await nodes[name]["FaultMode"].set_writable()   # clients can inject faults

    print(f"OPC UA server up with {N_MACHINES} machines at opc.tcp://localhost:4840/factory/")
    async with server:
        while True:
            for name, m in machines.items():
                n = nodes[name]
                m.fault_mode = await n["FaultMode"].read_value()
                m.step(1.0)
                await n["Temperature"].write_value(round(m.temperature, 2))
                await n["SpindleRPM"].write_value(round(m.spindle_rpm, 1))
                await n["PartCount"].write_value(ua.Variant(m.part_count, ua.VariantType.Int64))
                await n["State"].write_value(m.state)
                await n["Alarm"].write_value(m.alarm)
            await asyncio.sleep(1)


if __name__ == "__main__":
    logging.basicConfig(level=logging.WARNING)
    asyncio.run(main())