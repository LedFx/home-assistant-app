"""Starts LedFx as an app of Home Assistant, and sets up what Home Assistant
knows already: its MQTT broker, and Music Assistant's sound."""

import asyncio
import json
import logging
import os
import platform
import pwd
import signal
import sys
import urllib.request
from dataclasses import asdict, dataclass, fields, replace
from pathlib import Path
from typing import NotRequired, TypedDict, cast

import aiohttp

_LOGGER = logging.getLogger("home_assistant")
# What this app did shows at every log level that people can choose.
_LOGGER.setLevel(logging.INFO)

SETTINGS_FOLDER = Path("/config")
# LedFx's image has this user. LedFx and nginx run as it, without root's rights. Only this
# program is root: the Supervisor's socket and the options are root's.
USER = "ledfx"
OPTIONS_FILE = Path("/data/options.json")
# Beside LedFx's settings: Home Assistant keeps both when somebody uninstalls the app, and
# /data goes with it. What was set up is then not set up again.
MEMORY_FILE = SETTINGS_FOLDER / "home-assistant-app.json"
OLD_MEMORY_FILE = Path("/data/set-up.json")  # up to 3.0.0rc2

NGINX_TEMPLATE = Path("/app/nginx.conf")
NGINX_CONFIG = Path("/tmp/nginx.conf")

# LedFx's port when nobody opened one. It is on Home Assistant's computer, so it is a
# number that other programs don't use.
INNER_PORT = 28888
LOG_OPTIONS = {"warning": [], "info": ["-v"], "debug": ["-vv"]}

# What NumPy in LedFx needs of an Intel or AMD processor (x86-64-v2).
PROCESSOR_HAS = {"cx16", "lahf_lm", "pni", "popcnt", "sse4_1", "sse4_2", "ssse3"}

START_LIMIT_S = 120
# Music Assistant can start later than this app, when the computer starts.
SEARCHES = 10
BETWEEN_SEARCHES_S = float(os.getenv("BETWEEN_SEARCHES_S", "30"))
# LedFx needs some seconds to open a sound card after a start, and music has pauses.
SOUND_WITHIN_S = float(os.getenv("SOUND_WITHIN_S", "60"))

Json = dict[str, object]


class Options(TypedDict):
    """What somebody chose on the app's Configuration tab."""

    lights_in_home_assistant: NotRequired[bool]  # through MQTT
    log_level: str


class App(TypedDict):
    """What the Supervisor says of this app."""

    ip_address: str
    ingress_port: int
    network: dict[str, int | None]
    audio_input: NotRequired[str | None]


class Broker(TypedDict):
    """Home Assistant's MQTT broker."""

    host: str
    port: int | str
    username: NotRequired[str | None]
    password: NotRequired[str | None]
    ssl: NotRequired[bool]


# Of LedFx's API, only what this app reads.
class SoundInput(TypedDict):
    id: str
    kind: str
    name: str


class Sound(TypedDict):
    chosen_id: str | None
    items: list[SoundInput]
    state: str


class SendspinServer(TypedDict):
    name: str
    server_url: str


class Search(TypedDict):
    id: str
    status: str
    result: list[SendspinServer] | None


class Integration(TypedDict):
    id: str
    type: str
    config: Json


class Refused(Exception):
    """Home Assistant's Supervisor or LedFx said no."""


NOT_THIS_TIME = (
    Refused,
    aiohttp.ClientError,
    TimeoutError,
    # An answer that isn't as expected, as from another version of LedFx.
    AttributeError,
    LookupError,
    TypeError,
    ValueError,
)


@dataclass
class Memory:
    """What this app did in LedFx, so that it does nothing twice: what somebody
    changes or removes in LedFx stays that way."""

    updates_done: bool = False
    sound_added: bool = False  # the server is in LedFx, but maybe not chosen yet
    sound_done: bool = False
    mqtt_done: bool = False
    mqtt_id: str | None = None  # the integration that this app added
    mqtt_settings: Json | None = None  # and what it gave it

    @classmethod
    def load(cls) -> "Memory":
        file = MEMORY_FILE if MEMORY_FILE.exists() else OLD_MEMORY_FILE
        if not file.exists():
            return cls()
        try:
            stored = cast("Json", json.loads(file.read_text()))
            # The file can be from a newer app, and have more in it.
            known = {f.name: stored[f.name] for f in fields(cls) if f.name in stored}
        except (TypeError, ValueError) as error:
            _LOGGER.warning("%s can't be read: %r", file, error)
            return cls()
        memory = replace(cls(), **known)
        if file == OLD_MEMORY_FILE:
            memory.save()
        return memory

    def save(self) -> None:
        new = MEMORY_FILE.with_suffix(".new")
        new.unlink(missing_ok=True)
        # The folder is LedFx's: "x" follows no link that is there in place of the file.
        with new.open("x") as file:
            os.fchmod(file.fileno(), 0o600)
            json.dump(asdict(self), file)
        new.replace(MEMORY_FILE)
        OLD_MEMORY_FILE.unlink(missing_ok=True)


class Supervisor:
    """Home Assistant's Supervisor, which knows where the page belongs, and the broker."""

    def __init__(self) -> None:
        # The token over TCP is the old way, for a Supervisor without the socket.
        self._socket = os.getenv("SUPERVISOR_SOCKET", "")
        self._has_socket = Path(self._socket).is_socket()
        self._token = os.getenv("SUPERVISOR_TOKEN", "")

    async def ask(self, method: str, path: str, body: Json | None = None) -> object:
        if self._has_socket:
            session = aiohttp.ClientSession(
                connector=aiohttp.UnixConnector(self._socket)
            )
        else:
            session = aiohttp.ClientSession(
                headers={"Authorization": f"Bearer {self._token}"}
            )
        url = f"http://supervisor{path}"
        async with session, session.request(method, url, json=body) as response:
            answer = await response.json()
        if answer["result"] != "ok":
            raise Refused(answer.get("message", path))
        return answer["data"]


class LedFx:
    """The API of the LedFx that runs here."""

    def __init__(self, session: aiohttp.ClientSession, port: int) -> None:
        self._session = session
        self._address = f"http://127.0.0.1:{port}/api/v2"

    async def ask(self, method: str, path: str, body: Json | None = None) -> object:
        async with self._session.request(
            method, self._address + path, json=body
        ) as response:
            if response.status == 204:
                return None
            answer = await response.json()
            if response.status >= 400:
                raise Refused(answer.get("detail", f"{method} {path}"))
            return answer

    async def wait_until_it_answers(self) -> None:
        async with asyncio.timeout(START_LIMIT_S):
            while True:
                try:
                    await self.ask("GET", "/integrations")
                    return
                except (aiohttp.ClientError, Refused):
                    await asyncio.sleep(0.5)

    async def sound(self) -> Sound:
        return cast("Sound", await self.ask("GET", "/audio/devices"))

    async def integrations(self) -> list[Integration]:
        return cast("list[Integration]", await self.ask("GET", "/integrations"))

    async def find_sendspin_servers(self) -> list[SendspinServer]:
        job = cast("Search", await self.ask("POST", "/discovery/sendspin"))
        while job["status"] == "running":
            await asyncio.sleep(0.5)
            job = cast("Search", await self.ask("GET", f"/jobs/{job['id']}"))
        return job["result"] or []


async def announce_ledfx(supervisor: Supervisor, port: int) -> None:
    """Home Assistant then offers LedFx's integration, if somebody installed it. It
    uses the network of the computer, as this app does."""
    message: Json = {"service": "ledfx", "config": {"host": "127.0.0.1", "port": port}}
    await supervisor.ask("POST", "/discovery", message)


async def leave_updates_to_home_assistant(ledfx: LedFx, memory: Memory) -> None:
    if memory.updates_done:
        return
    await ledfx.ask("PATCH", "/config", {"check_for_updates": False})
    memory.updates_done = True
    memory.save()


def _somebody_chose(sound: Sound, card: str | None) -> bool:
    """Whether the input of LedFx is a person's choice. Once an effect wants sound,
    LedFx opens the system's input and keeps it as the choice by itself. card is what
    somebody chose for this app in Home Assistant."""
    if not sound["chosen_id"]:
        return False
    [chosen] = [i for i in sound["items"] if i["id"] == sound["chosen_id"]]
    by_itself = chosen["kind"] == "system" and chosen["name"] == "default"
    return not by_itself or bool(card) or sound["state"] == "running"


async def _somebody_uses(ledfx: LedFx, card: str | None) -> bool:
    """Whether the input of LedFx is a person's choice, or hears a sound soon."""
    end = asyncio.get_running_loop().time() + SOUND_WITHIN_S
    while asyncio.get_running_loop().time() < end:
        sound = await ledfx.sound()
        if _somebody_chose(sound, card):
            return True
        if not sound["chosen_id"]:
            return False
        # LedFx says "running" up to a second after the last sound.
        await asyncio.sleep(0.5)
    return False


async def listen_to_music_assistant(
    ledfx: LedFx, memory: Memory, card: str | None
) -> None:
    """Take the sound of the only Sendspin server there is, unless somebody chose
    a sound input. Music Assistant is such a server."""
    # 3.0.0rc1 also set sound_done when LedFx had chosen by itself.
    if memory.sound_done and memory.sound_added:
        return
    for search in range(SEARCHES):
        if search:
            await asyncio.sleep(BETWEEN_SEARCHES_S)
        found = await ledfx.find_sendspin_servers()
        sound = await ledfx.sound()
        if _somebody_chose(sound, card):
            break
        if await ledfx.ask("GET", "/sendspin-servers"):
            # An earlier start got no further.
            if memory.sound_added and not await _somebody_uses(ledfx, card):
                await _choose_the_server(ledfx)
            break
        if memory.sound_added:
            break  # Somebody removed it.
        if len(found) > 1:
            _LOGGER.warning("Several Sendspin servers: choose one on LedFx's page")
            return
        if found:
            if await _somebody_uses(ledfx, card):
                break
            server: Json = {
                "name": found[0]["name"],
                "server_url": found[0]["server_url"],
            }
            await ledfx.ask("POST", "/sendspin-servers", server)
            memory.sound_added = True
            memory.save()
            await _choose_the_server(ledfx)
            _LOGGER.info("LedFx listens to %s", found[0]["name"])
            break
    else:
        return  # The next start looks again.
    memory.sound_done = True
    memory.save()


async def _choose_the_server(ledfx: LedFx) -> None:
    sound = await ledfx.sound()
    [server_id] = [i["id"] for i in sound["items"] if i["kind"] == "sendspin"]
    await ledfx.ask("PATCH", "/config", {"audio": {"audio_device_id": server_id}})


async def show_the_lights_in_home_assistant(
    supervisor: Supervisor, ledfx: LedFx, memory: Memory, wanted: bool | None
) -> None:
    """Connect LedFx to Home Assistant's broker, if somebody wants that. LedFx's
    integration needs none, and with both each light is there twice.

    None is what nobody chose. Up to 3.0.0rc2.1 the app connected then, and who has
    that connection keeps it."""
    if wanted is None and not memory.mqtt_done:
        return
    integrations = await ledfx.integrations()
    ours = [i for i in integrations if i["id"] == memory.mqtt_id]
    if wanted is False:
        if ours:
            await ledfx.ask("DELETE", f"/integrations/{memory.mqtt_id}")
        memory.mqtt_done = False
        memory.mqtt_id = memory.mqtt_settings = None
        memory.save()
        return
    try:
        broker = cast("Broker", await supervisor.ask("GET", "/services/mqtt"))
    except Refused as no_broker:
        _LOGGER.info("No MQTT broker from Home Assistant: %s", no_broker)
        return
    settings: Json = {
        "ip_address": broker["host"],
        "port": int(broker["port"]),
        "username": broker.get("username") or "",
        "password": broker.get("password") or "",
        "tls": bool(broker.get("ssl")),
    }
    if not memory.mqtt_done:
        # Settings from another LedFx can have the integration already.
        if not any(i.get("type") == "mqtt_hass" for i in integrations):
            new: Json = {"type": "mqtt_hass", "active": True, "config": settings}
            added = cast("Integration", await ledfx.ask("POST", "/integrations", new))
            memory.mqtt_id = added["id"]
            memory.mqtt_settings = settings
            _LOGGER.info("LedFx's lights and scenes appear in Home Assistant")
        memory.mqtt_done = True
        memory.save()
        return

    given = memory.mqtt_settings
    if not ours or given is None or settings == given:
        return
    # LedFx never shows the password, so only the others can be compared.
    if any(ours[0]["config"][k] != given[k] for k in given if k != "password"):
        return
    path = f"/integrations/{memory.mqtt_id}"
    await ledfx.ask("PATCH", path, {"config": settings})
    memory.mqtt_settings = settings
    memory.save()
    _LOGGER.info("LedFx has the new settings of Home Assistant's MQTT broker")


async def set_up(
    supervisor: Supervisor, options: Options, port: int, card: str | None
) -> None:
    async with aiohttp.ClientSession() as session:
        ledfx = LedFx(session, port)
        await ledfx.wait_until_it_answers()
        memory = Memory.load()
        for step in (
            announce_ledfx(supervisor, port),
            leave_updates_to_home_assistant(ledfx, memory),
            show_the_lights_in_home_assistant(
                supervisor, ledfx, memory, options.get("lights_in_home_assistant")
            ),
            listen_to_music_assistant(ledfx, memory, card),
        ):
            try:
                await step
            except NOT_THIS_TIME as error:
                # LedFx works without it, and the next start tries again.
                _LOGGER.warning("Not set up: %r", error)


def write_nginx_config(app: App, ledfx_port: int) -> None:
    NGINX_CONFIG.write_text(
        NGINX_TEMPLATE.read_text()
        .replace("APP_ADDRESS", app["ip_address"])
        .replace("INGRESS_PORT", str(app["ingress_port"]))
        .replace("LEDFX_PORT", str(ledfx_port))
    )


def give_the_settings_to_ledfx() -> None:
    """They were root's up to 3.0.0rc2.2, and a file that somebody puts there still is."""
    user = pwd.getpwnam(USER)
    for folder, _, files in os.walk(SETTINGS_FOLDER):
        for path in (folder, *(os.path.join(folder, name) for name in files)):
            if os.lstat(path).st_uid != user.pw_uid:
                os.lchown(path, user.pw_uid, user.pw_gid)


async def run(options: Options) -> int:
    supervisor = Supervisor()
    app = cast("App", await supervisor.ask("GET", "/addons/self/info"))
    open_port = app["network"]["8888/tcp"]  # None, or what somebody typed there
    port = open_port or INNER_PORT
    # LedFx's image has a sound server of its own; here it is Home Assistant's.
    environment = {
        name: value
        for name, value in os.environ.items()
        if name
        not in ("PULSE_SERVER", "PULSE_COOKIE", "SUPERVISOR_TOKEN", "HASSIO_TOKEN")
    }
    environment["HOME"] = pwd.getpwnam(USER).pw_dir
    write_nginx_config(app, port)
    give_the_settings_to_ledfx()
    process = await asyncio.create_subprocess_exec(
        "ledfx",
        *("--config", str(SETTINGS_FOLDER)),
        *("--host", "0.0.0.0" if open_port else "127.0.0.1"),
        *("--port", str(port)),
        "--no-tray",
        *LOG_OPTIONS[options["log_level"]],
        env=environment,
        user=USER,
        group=USER,
        extra_groups=[],
    )
    nginx = await asyncio.create_subprocess_exec(
        *("nginx", "-e", "stderr", "-c", str(NGINX_CONFIG)),
        env=environment,
        user=USER,
        group=USER,
        extra_groups=[],
    )
    loop = asyncio.get_running_loop()
    for number in (signal.SIGTERM, signal.SIGINT):
        loop.add_signal_handler(number, process.send_signal, signal.SIGTERM)
    setting_up = asyncio.create_task(
        set_up(supervisor, options, port, app.get("audio_input"))
    )
    ledfx_ends = asyncio.create_task(process.wait())
    nginx_ends = asyncio.create_task(nginx.wait())
    await asyncio.wait((ledfx_ends, nginx_ends), return_when=asyncio.FIRST_COMPLETED)
    setting_up.cancel()
    if nginx_ends.done():
        # Without it nobody sees LedFx's page: Home Assistant starts the app again.
        process.terminate()
        await ledfx_ends
        return 1
    nginx.terminate()
    await nginx_ends
    return ledfx_ends.result()


def processor_is_new_enough() -> bool:
    """A virtual machine can show an older processor than the computer has."""
    if platform.machine() != "x86_64":
        return True
    shown = Path("/proc/cpuinfo").read_text().splitlines()
    flags = next(line for line in shown if line.startswith("flags"))
    return PROCESSOR_HAS <= set(flags.split())


def is_healthy() -> bool:
    address = Path(os.environ["LEDFX_HTTP_ADDRESS_FILE"]).read_text()
    with urllib.request.urlopen(f"http://{address}/api/info", timeout=8) as answer:
        return answer.status == 200


if __name__ == "__main__":
    if "--is-healthy" in sys.argv:
        sys.exit(not is_healthy())
    logging.basicConfig(format="[%(levelname)-8s] %(name)-30s : %(message)s")
    if not processor_is_new_enough():
        _LOGGER.error(
            "LedFx needs a newer processor than this computer shows. In a virtual"
            ' machine, set the type of the processor to "host" (Proxmox: Hardware >'
            " Processors > Type), shut the machine down and start it again."
        )
        sys.exit(1)
    sys.exit(asyncio.run(run(json.loads(OPTIONS_FILE.read_text()))))
