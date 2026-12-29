#!/app/.venv/bin/python
"""A LedFx whose list of sound inputs the app can't read. The rest it answers as
LedFx does, as far as the app asks for it."""

import argparse
import asyncio
import signal

from aiohttp import web

FOUND = {"name": "Music Assistant", "server_url": "ws://172.30.32.30:8927/sendspin"}
SERVERS: list[dict[str, str]] = []


async def answer(request: web.Request) -> web.Response:
    asked = f"{request.method} {request.path.removeprefix('/api/v2')}"
    print("asked:", asked, flush=True)
    if asked == "POST /sendspin-servers":
        SERVERS.append(await request.json())
    answers: dict[str, object] = {
        "GET /integrations": [],
        "PATCH /config": {},
        "POST /discovery/sendspin": {
            "id": "1",
            "status": "succeeded",
            "result": [FOUND],
        },
        "GET /sendspin-servers": SERVERS,
        "POST /sendspin-servers": FOUND,
        "GET /audio/devices": {"chosen_id": None, "new_name_of_the_list": []},
    }
    return web.json_response(answers[asked])


async def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int)
    parser.add_argument("--proxy-port", type=int)
    options, _others = parser.parse_known_args()
    app = web.Application()
    app.router.add_route("*", "/{path:.*}", answer)
    runner = web.AppRunner(app)
    await runner.setup()
    await web.TCPSite(runner, "127.0.0.1", options.port).start()
    if options.proxy_port:
        await web.TCPSite(runner, "0.0.0.0", options.proxy_port).start()
    stop = asyncio.Event()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, stop.set)
    await stop.wait()


asyncio.run(main())
