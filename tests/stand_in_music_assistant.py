"""A Sendspin server, from the library that Music Assistant uses, with a tone."""

import array
import asyncio
import math
import sys

from aiosendspin.noise.keys import Identity
from aiosendspin.noise.trust_store import InMemoryServerPairingStore
from aiosendspin.server import AudioFormat, ClientConnectedEvent, SendspinServer

RATE = 48000
CHUNK_S = 0.1


def tone(start: int) -> bytes:
    samples = array.array("h")
    for n in range(start, start + int(RATE * CHUNK_S)):
        samples.append(int(20000 * math.sin(2 * math.pi * 440 * n / RATE)))
    return samples.tobytes()


async def main(address: str, name: str) -> None:
    server = SendspinServer(
        asyncio.get_running_loop(),
        Identity.generate(),
        name,
        pairing_store=InMemoryServerPairingStore(),
    )
    came: asyncio.Queue[str] = asyncio.Queue()

    def on_event(_server: SendspinServer, event: object) -> None:
        if isinstance(event, ClientConnectedEvent):
            came.put_nowait(event.client_id)

    server.add_event_listener(on_event)
    await server.start_server(
        host=address, advertise_addresses=[address], discover_clients=False
    )
    print("ready", flush=True)
    client_id = await came.get()
    await server.approve_unpaired(client_id)
    client = server.get_client(client_id)
    assert client
    print("connected:", client.name, flush=True)
    stream = client.group.start_stream()
    sent = 0
    while True:
        stream.prepare_audio(tone(sent), AudioFormat(RATE, 16, 1))
        await stream.commit_audio()
        sent += int(RATE * CHUNK_S)
        await stream.sleep_to_limit_buffer(1_000_000)


asyncio.run(main(sys.argv[1], sys.argv[2]))
