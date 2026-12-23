"""What stands between a browser and an app's page in Home Assistant, on loopback.

It treats requests as Home Assistant and its Supervisor do (ingress.py in
home-assistant/core and in home-assistant/supervisor): the browser's Host and
Origin go on unchanged, and the path loses the folder that the page is in.

    python ingress_proxy.py LISTEN_PORT HTTP://APP:PORT [SOURCE_ADDRESS]
"""

import asyncio
import sys

import aiohttp
from aiohttp import web
from multidict import CIMultiDict

TOKEN = "Xs3VTestToken-1"
FOLDER = f"/api/hassio_ingress/{TOKEN}"
NOT_PASSED_ON = {
    "accept-encoding",
    "content-encoding",
    "content-length",
    "sec-websocket-extensions",
    "sec-websocket-key",
    "sec-websocket-protocol",
    "sec-websocket-version",
    "transfer-encoding",
}
NOT_PASSED_BACK = {
    "content-encoding",
    "content-length",
    "transfer-encoding",
}


def request_headers(request: web.Request) -> CIMultiDict[str]:
    headers = CIMultiDict(
        (name, value)
        for name, value in request.headers.items()
        if name.lower() not in NOT_PASSED_ON
    )
    headers["X-Ingress-Path"] = headers["X-Forwarded-Prefix"] = FOLDER
    headers["X-Forwarded-Host"] = request.host
    headers["X-Forwarded-Proto"] = request.scheme
    headers["X-Forwarded-For"] = request.remote or ""
    headers["X-Remote-User-Id"] = "test"
    return headers


async def pass_messages(
    source: web.WebSocketResponse | aiohttp.ClientWebSocketResponse,
    target: web.WebSocketResponse | aiohttp.ClientWebSocketResponse,
) -> None:
    async for message in source:
        if message.type is aiohttp.WSMsgType.TEXT:
            await target.send_str(message.data)
        elif message.type is aiohttp.WSMsgType.BINARY:
            await target.send_bytes(message.data)


def ingress(app_url: str, source_address: str | None) -> web.Application:
    app = web.Application(client_max_size=64 * 1024 * 1024)

    async def session(app: web.Application):
        local = (source_address, 0) if source_address else None
        connector = aiohttp.TCPConnector(local_addr=local)
        async with aiohttp.ClientSession(
            connector=connector, auto_decompress=True
        ) as client:
            app[CLIENT] = client
            yield

    async def handle(request: web.Request) -> web.StreamResponse:
        url = f"{app_url}/{request.match_info['path']}"
        if request.query_string:
            url += f"?{request.query_string}"
        client = request.app[CLIENT]
        headers = request_headers(request)
        if request.headers.get("Upgrade", "").lower() == "websocket":
            try:
                upstream = await client.ws_connect(url, headers=headers)
            except aiohttp.WSServerHandshakeError as error:
                return web.Response(status=502, text=f"websocket: {error.status}")
            browser = web.WebSocketResponse(max_msg_size=16 * 1024 * 1024)
            await browser.prepare(request)
            both = [
                asyncio.ensure_future(pass_messages(browser, upstream)),
                asyncio.ensure_future(pass_messages(upstream, browser)),
            ]
            await asyncio.wait(both, return_when=asyncio.FIRST_COMPLETED)
            await upstream.close()
            await browser.close()
            return browser
        async with client.request(
            request.method,
            url,
            headers=headers,
            data=await request.read(),
            allow_redirects=False,
        ) as answer:
            back = web.Response(
                status=answer.status,
                headers=CIMultiDict(
                    (name, value)
                    for name, value in answer.headers.items()
                    if name.lower() not in NOT_PASSED_BACK
                ),
                body=await answer.read(),
            )
            return back

    async def home_assistant(_request: web.Request) -> web.Response:
        """Home Assistant shows an app's page in a frame of its own page."""
        frame = f'<iframe src="{FOLDER}/" style="border:0;width:100vw;height:100vh">'
        return web.Response(
            text=f'<!doctype html><body style="margin:0">{frame}</iframe>',
            content_type="text/html",
        )

    app.cleanup_ctx.append(session)
    app.router.add_get("/", home_assistant)
    app.router.add_route("*", FOLDER + "/{path:.*}", handle)
    return app


CLIENT = web.AppKey("client", aiohttp.ClientSession)

if __name__ == "__main__":
    web.run_app(
        ingress(sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None),
        host="127.0.0.1",
        port=int(sys.argv[1]),
        print=None,
    )
