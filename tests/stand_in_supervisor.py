"""What this app asks of Home Assistant's Supervisor, and its ingress.

It answers over the socket that apps get, and over TCP to those with the token.
/state/mqtt.json holds what the service "mqtt" has; without it there is none.
/state/port holds the port that somebody opened on the app's page; empty is none.
/state/card holds the sound card that somebody chose there; empty is none.
/state/discovery.json gets what the app announces to Home Assistant.
"""

import asyncio
import json
from pathlib import Path

from aiohttp import web
from aiohttp.typedefs import Handler
from ingress_proxy import ingress

ADDRESS = "172.30.32.2"
APP = "172.30.32.10"
INGRESS_PORT = 62001
TOKEN = "token-of-the-test"
SOCKET = Path("/run/supervisor/api/supervisor.sock")
MQTT = Path("/state/mqtt.json")
PORT = Path("/state/port")
CARD = Path("/state/card")
DISCOVERY = Path("/state/discovery.json")


@web.middleware
async def only_with_the_token(
    request: web.Request, handler: Handler
) -> web.StreamResponse:
    over_tcp = request.transport and request.transport.get_extra_info("peername")
    if over_tcp and request.headers.get("Authorization") != f"Bearer {TOKEN}":
        return web.json_response(
            {"result": "error", "message": "forbidden"}, status=403
        )
    return await handler(request)


async def info(_request: web.Request) -> web.Response:
    opened = PORT.read_text()
    data = {
        "ip_address": APP,
        "ingress_port": INGRESS_PORT,
        "network": {"8888/tcp": int(opened) if opened else None},
        "audio_input": CARD.read_text() or None,
    }
    return web.json_response({"result": "ok", "data": data})


async def mqtt(_request: web.Request) -> web.Response:
    if not MQTT.exists():
        message = "Service not enabled"
        return web.json_response({"result": "error", "message": message}, status=400)
    return web.json_response({"result": "ok", "data": json.loads(MQTT.read_text())})


async def discovery(request: web.Request) -> web.Response:
    DISCOVERY.write_text(await request.text())
    return web.json_response({"result": "ok", "data": {"uuid": "1"}})


async def main() -> None:
    supervisor = web.Application(middlewares=[only_with_the_token])
    supervisor.router.add_get("/addons/self/info", info)
    supervisor.router.add_get("/services/mqtt", mqtt)
    supervisor.router.add_post("/discovery", discovery)
    runner = web.AppRunner(supervisor)
    await runner.setup()
    await web.TCPSite(runner, ADDRESS, 80).start()
    SOCKET.parent.mkdir(parents=True, exist_ok=True)
    SOCKET.unlink(missing_ok=True)
    await web.UnixSite(runner, str(SOCKET)).start()

    pages = web.AppRunner(ingress(f"http://{APP}:{INGRESS_PORT}", ADDRESS))
    await pages.setup()
    await web.TCPSite(pages, "127.0.0.1", 8123).start()
    print("ready", flush=True)
    await asyncio.Event().wait()


asyncio.run(main())
