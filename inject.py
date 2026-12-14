"""Usage: python inject.py cnc2 overheat   (modes: none, overheat, jam, wear)"""
import asyncio
import sys

from asyncua import Client

NAMESPACE = "urn:minifactory"


async def main(machine, mode):
    async with Client("opc.tcp://localhost:4840/factory/") as client:
        idx = await client.get_namespace_index(NAMESPACE)
        node = await client.nodes.objects.get_child(
            [f"{idx}:Line1", f"{idx}:{machine}", f"{idx}:FaultMode"]
        )
        await node.write_value(mode)
        print(f"{machine} fault mode -> {mode}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1], sys.argv[2]))