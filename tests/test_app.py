"""Runs the app's image as Home Assistant does, with stand-ins for Home Assistant
and Music Assistant, and a real MQTT broker. As on Home Assistant's computer, all of
them share one network, here one without a way out, and have an address each.

    docker build -t ledfx-app:test ledfx
    APP_IMAGE=ledfx-app:test uv run pytest tests
"""

import base64
import json
import os
import platform
import re
import subprocess
import time
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import TypedDict, cast

import pytest

IMAGE = os.environ["APP_IMAGE"]
STAND_INS = "ledfx-app-stand-ins"
BROKER_IMAGE = "eclipse-mosquitto:2"
HERE = Path(__file__).parent
PROFILE = (HERE.parent / "ledfx" / "apparmor.txt").read_text()
# What root may do in the app. Docker takes the rest away here, as AppArmor does in
# Home Assistant.
RIGHTS = re.findall(r"^  capability (\w+),$", PROFILE, re.MULTILINE)
# The name of the profile, once the computer has it. CI loads it: see test.yml.
APPARMOR = os.getenv("APP_APPARMOR", "")
FOLDER = "/api/hassio_ingress/Xs3VTestToken-1"
ELSEWHERE = "home.example.org"  # a name that LedFx can't know

SUPERVISOR = "172.30.32.2"
APP = "172.30.32.10"
BROKER = "172.30.32.20"
MUSIC = "172.30.32.30"
MUSIC_2 = "172.30.32.31"
NEIGHBOUR = "172.30.32.40"
IN_THE_NETWORK = ("--network", "container:computer")


class Integration(TypedDict):
    id: str
    type: str
    status: str
    config: dict[str, object]


class SoundInput(TypedDict):
    id: str
    kind: str
    name: str


class Sound(TypedDict):
    chosen_id: str | None
    items: list[SoundInput]
    state: str


class Light(TypedDict):
    id: str
    name: str


def docker(*arguments: str, given: str | None = None, check: bool = True) -> str:
    done = subprocess.run(
        ["docker", *arguments], input=given, capture_output=True, text=True, check=False
    )
    if check and done.returncode:
        raise AssertionError(f"docker {arguments[0]}: {done.stderr or done.stdout}")
    return done.stdout


def logs(name: str) -> str:
    done = subprocess.run(
        ["docker", "logs", name], capture_output=True, text=True, check=False
    )
    return done.stdout + done.stderr


def eventually[T](look: Callable[[], T], seconds: float = 60) -> T:
    """What look returns once it is true."""
    end = time.monotonic() + seconds
    while True:
        try:
            if seen := look():
                return seen
            problem = f"still {seen!r}"
        except AssertionError as error:
            problem = str(error)
        if time.monotonic() > end:
            others = "".join(logs(name)[-1500:] for name in ("music", "supervisor"))
            raise AssertionError(f"{problem}\n{others}\n{logs('app')[-3000:]}")
        time.sleep(0.5)


ASK = """
import http.client, json, sys, urllib.parse
source, method, url, host, origin, body, more = sys.argv[1:]
url = urllib.parse.urlsplit(url)
headers = {"Content-Type": "application/json", "Host": host or url.netloc, **json.loads(more)}
if origin: headers["Origin"] = origin
connection = http.client.HTTPConnection(url.netloc, timeout=20, source_address=(source, 0))
try:
    connection.request(method, url.path + "?" + url.query, body or None, headers)
except ConnectionRefusedError:
    print(0); sys.exit()
answer = connection.getresponse()
print(answer.status)
if answer.status != 101: print(answer.read().decode())
"""


def request(
    source: str,
    method: str,
    url: str,
    *,
    host: str = "",
    origin: str = "",
    body: object = None,
    headers: dict[str, str] | None = None,
) -> tuple[int, str]:
    """The status and the text of the answer, or 0 when nobody listens there."""
    text = "" if body is None else json.dumps(body)
    more = json.dumps(headers or {})
    ask = ("python", "-c", ASK, source, method, url, host, origin, text, more)
    status, _, answer = docker("exec", "supervisor", *ask).partition("\n")
    return int(status), answer


def ledfx(method: str, path: str, body: object = None) -> object:
    """LedFx's API as the page uses it: through Home Assistant, from outside."""
    url = f"http://127.0.0.1:8123{FOLDER}/api/v2{path}"
    status, answer = request("127.0.0.1", method, url, host=ELSEWHERE, body=body)
    assert 200 <= status < 300, f"{method} {path}: {status} {answer[:500]}"
    return json.loads(answer) if answer.strip() else None


def sound() -> Sound:
    return cast("Sound", ledfx("GET", "/audio/devices"))


def lights() -> list[Light]:
    return cast("list[Light]", ledfx("GET", "/virtuals"))


def put_file(container: str, path: str, content: str) -> None:
    docker("exec", "-i", container, "sh", "-c", f"cat > {path}", given=content)


@pytest.fixture(scope="session")
def stand_ins() -> None:
    build = ("build", "-q", "-t", STAND_INS, "--build-arg", f"APP_IMAGE={IMAGE}")
    docker(*build, str(HERE))


@pytest.fixture
def network(stand_ins: None) -> Iterator[None]:
    names = ("app", "sound", "supervisor", "broker", "music", "music2", "computer")
    volumes = ("app-data", "app-config", "supervisor-run", "sound-run")

    def clean() -> None:
        docker("rm", "-f", "-v", *names, check=False)
        docker("volume", "rm", "-f", *volumes, check=False)
        docker("network", "rm", "app-test", check=False)

    clean()
    subnet = "172.30.32.0/23"
    docker("network", "create", "--internal", "--subnet", subnet, "app-test")
    others = (SUPERVISOR, BROKER, MUSIC, MUSIC_2, NEIGHBOUR)
    addresses = "".join(f"ip addr add {other}/23 dev eth0; " for other in others)
    docker(
        *("run", "-d", "--name", "computer", "--network", "app-test", "--ip", APP),
        *("--cap-add", "NET_ADMIN", "--add-host", f"supervisor:{SUPERVISOR}"),
        *("--add-host", f"core-mosquitto:{BROKER}", "--entrypoint", "sh"),
        *(BROKER_IMAGE, "-c", f"{addresses} echo ready; exec sleep 100000"),
    )
    eventually(lambda: "ready" in logs("computer"), 10)
    start_python("supervisor", "stand_in_supervisor.py")
    yield
    clean()


def start_python(name: str, script: str, *arguments: str) -> None:
    docker(
        *("run", "-d", "--name", name, *IN_THE_NETWORK),
        *("-v", "supervisor-run:/run/supervisor", STAND_INS, script, *arguments),
    )
    eventually(lambda: "ready" in logs(name), 30)


def start_broker(password: str) -> None:
    script = (
        'mosquitto_passwd -b -c /tmp/users addons "$0" && chmod 644 /tmp/users && '
        f"printf 'listener 1883 {BROKER}\nallow_anonymous false\npassword_file /tmp/users\n' "
        "> /tmp/m.conf && exec mosquitto -c /tmp/m.conf"
    )
    docker("rm", "-f", "-v", "broker", check=False)
    docker(
        *("run", "-d", "--name", "broker", *IN_THE_NETWORK),
        *("--entrypoint", "sh", BROKER_IMAGE, "-c", script, password),
    )
    service = {
        "host": "core-mosquitto",
        "port": 1883,
        "ssl": False,
        "protocol": "3.1.1",
        "username": "addons",
        "password": password,
    }
    put_file("supervisor", "/state/mqtt.json", json.dumps(service))


def start_app(
    *,
    over_socket: bool = True,
    config: object = None,
    ledfx_is: str | None = None,
    open_port: int | None = None,
    card: str = "",
    **options: object,
) -> None:
    given = {
        "lights_in_home_assistant": True,  # None is what nobody chose
        "log_level": "info",
        **options,
    }
    given = {name: value for name, value in given.items() if value is not None}
    docker("stop", "-t", "30", "app", check=False)  # as Home Assistant does
    docker("rm", "-f", "-v", "app", check=False)
    put_file("supervisor", "/state/port", str(open_port or ""))
    put_file("supervisor", "/state/card", card)
    volumes = ("-v", "app-data:/data", "-v", "app-config:/config")
    files: dict[str, object] = {"/data/options.json": given}
    if config is not None:
        files["/config/config.json"] = config
    for path, content in files.items():
        docker(
            *("run", "-i", "--rm", "--user", "0", "--network", "none", *volumes),
            *("--entrypoint", "sh", IMAGE, "-c", f"umask 077; cat > {path}"),
            given=json.dumps(content),
        )
    if over_socket:
        way = ("-e", "SUPERVISOR_SOCKET=/run/supervisor/api/supervisor.sock")
    else:
        way = ("-e", "SUPERVISOR_TOKEN=token-of-the-test")
    if ledfx_is:
        script = f"{HERE}/{ledfx_is}:/app/.venv/bin/ledfx:ro"
        way = (*way, "-v", script)
    sound = (
        *("-v", "sound-run:/run/audio:ro"),
        *("-v", f"{HERE}/sound/client.conf:/etc/pulse/client.conf:ro"),
        *("-v", f"{HERE}/sound/asound.conf:/etc/asound.conf:ro"),
    )
    rights = [f"--cap-add={right}" for right in RIGHTS]
    if APPARMOR:
        rights.append(f"--security-opt=apparmor={APPARMOR}")
    docker(
        *("run", "-d", "--name", "app", *IN_THE_NETWORK, "--init", *volumes, *way),
        *("--cap-drop=ALL", *rights, *sound),
        *("-v", "supervisor-run:/run/supervisor", "-e", "BETWEEN_SEARCHES_S=1"),
        *("-e", "SOUND_WITHIN_S=20", IMAGE),
    )
    eventually(lambda: ledfx("GET", "/integrations") is not None, 60)


def of_home_assistant() -> list[Integration]:
    every = cast("list[Integration]", ledfx("GET", "/integrations"))
    return [i for i in every if i["type"] == "mqtt_hass"]


def connected() -> list[Integration]:
    return [i for i in of_home_assistant() if i["status"] == "connected"]


MEMORY = "/config/home-assistant-app.json"


def memory() -> dict[str, object]:
    return json.loads(docker("exec", "app", "cat", MEMORY))


def test_a_new_app_hears_music_assistant_and_shows_up_in_home_assistant(
    network: None,
) -> None:
    start_python("music", "stand_in_music_assistant.py", MUSIC, "Music Assistant")
    start_broker("first")
    start_app()

    eventually(connected)
    # Home Assistant says "online" when it starts. LedFx answers within 10 seconds.
    login = f"-h {BROKER} -u addons -P first"
    listen = f"mosquitto_sub {login} -t 'homeassistant/#' -F %t -W 14"
    say = f"sleep 1; mosquitto_pub {login} -t homeassistant/status -m online"
    heard = docker("exec", "broker", "sh", "-c", f"({say}) & {listen}", check=False)
    assert "homeassistant/switch/ledfxlights/config" in heard

    eventually(lambda: memory()["sound_done"])
    assert chosen_sound() == ["sendspin"]
    eventually(lambda: sound()["state"] == "running")
    assert ledfx("GET", "/config?key=check_for_updates") == {"check_for_updates": False}


def test_only_home_assistant_reaches_ledfx(network: None) -> None:
    start_app(over_socket=False)
    page_url = f"http://127.0.0.1:8123{FOLDER}/"
    status, page = request("127.0.0.1", "GET", page_url, host=ELSEWHERE)
    assert (status, '<div id="app">' in page) == (200, True)
    assert request(NEIGHBOUR, "GET", f"http://{APP}:62001/api/info")[0] == 403
    assert "[emerg]" not in logs("app")  # nginx has the rights that it needs
    # Nobody listens on another address of the same computer.
    assert request(SUPERVISOR, "GET", f"http://{NEIGHBOUR}:62001/api/info")[0] == 0
    for port in (8888, 28888):
        assert request(NEIGHBOUR, "GET", f"http://{APP}:{port}/api/info")[0] == 0


def announced(port: int) -> bool:
    """Whether Home Assistant hears that LedFx is at this port, for its integration."""
    seen = json.loads(docker("exec", "supervisor", "cat", "/state/discovery.json"))
    return seen == {"service": "ledfx", "config": {"host": "127.0.0.1", "port": port}}


def test_it_tells_the_integration_where_ledfx_is(network: None) -> None:
    """Home Assistant uses the network of the computer, as the app does."""
    websocket = {
        "Connection": "Upgrade",
        "Upgrade": "websocket",
        "Sec-WebSocket-Version": "13",
        "Sec-WebSocket-Key": base64.b64encode(os.urandom(16)).decode(),
    }
    for open_port, port in ((None, 28888), (8899, 8899), (None, 28888)):
        start_app(open_port=open_port)
        eventually(lambda port=port: announced(port))
        for path, headers, status in (
            ("/api/v2/system", None, 200),
            ("/api/v2/websocket", websocket, 101),
        ):
            url = f"http://127.0.0.1:{port}{path}"
            seen = request("127.0.0.1", "GET", url, headers=headers)[0]
            assert (path, seen) == (path, status)


def test_a_page_of_another_site_changes_nothing(network: None) -> None:
    start_app()
    url = f"http://127.0.0.1:8123{FOLDER}/api/v2/config"
    for origin, status in (
        (f"https://{ELSEWHERE}", 200),
        ("https://evil.example", 403),
        (f"https://{ELSEWHERE}.evil.example", 403),
        (f"https://evil.example/{ELSEWHERE}", 403),
        ("null", 403),
    ):
        change = {"global_brightness": 0.5}
        seen = request(
            *("127.0.0.1", "PATCH", url), host=ELSEWHERE, origin=origin, body=change
        )
        assert (origin, seen[0]) == (origin, status)


def test_an_open_port_has_the_check_of_the_name(network: None) -> None:
    start_app(open_port=8899)
    url = f"http://{APP}:8899/api/info"
    assert request(NEIGHBOUR, "GET", url)[0] == 200
    assert request(NEIGHBOUR, "GET", url, host=ELSEWHERE)[0] == 403


@pytest.mark.skipif(platform.machine() != "x86_64", reason="only Intel and AMD")
def test_it_says_what_to_do_about_an_old_processor(tmp_path: Path) -> None:
    """Proxmox shows this one to a virtual machine without a type of processor."""
    shown = tmp_path / "cpuinfo"
    shown.write_text(
        "model name\t: Common KVM processor\n"
        "flags\t\t: fpu vme de pse tsc msr pae mce cx8 apic sep mtrr pge mca cmov pat pse36 "
        "clflush mmx fxsr sse sse2 ht syscall nx lm rep_good nopl pni cx16 x2apic hypervisor "
        "lahf_lm cmp_legacy 3dnowprefetch vmmcall\n"
    )
    seen = subprocess.run(
        ["docker", "run", "--rm", "-v", f"{shown}:/proc/cpuinfo:ro", IMAGE],
        capture_output=True,
        text=True,
        check=False,
    )
    assert len(seen.stderr.splitlines()) == 1  # and no traceback
    assert seen.returncode == 1


def test_it_ends_when_nobody_can_see_its_page(network: None) -> None:
    """Home Assistant then starts it again, if somebody turned its watchdog on."""
    start_app()
    docker("exec", "app", "sh", "-c", "kill $(cat /tmp/nginx.pid)")
    state = ("inspect", "app", "-f", "{{.State.Status}} {{.State.ExitCode}}")
    eventually(lambda: docker(*state).strip() == "exited 1", 30)


def test_a_new_app_leaves_mqtt_alone_until_somebody_wants_it(network: None) -> None:
    start_python("music", "stand_in_music_assistant.py", MUSIC, "Music Assistant")
    start_broker("first")
    start_app(lights_in_home_assistant=None)
    eventually(lambda: memory()["sound_done"])  # comes after MQTT
    assert of_home_assistant() == []
    start_app(lights_in_home_assistant=True)
    eventually(connected)


def test_a_connection_from_before_stays_if_nobody_chose(network: None) -> None:
    """Up to 3.0.0rc2.1 the app connected by itself."""
    start_broker("first")
    start_app()
    [ours] = eventually(connected)
    eventually(lambda: memory()["mqtt_done"])
    start_broker("second")
    start_app(lights_in_home_assistant=None)
    assert [i["id"] for i in eventually(connected)] == [ours["id"]]


def test_a_new_password_of_the_broker_arrives(network: None) -> None:
    start_broker("first")
    start_app()
    eventually(connected)
    start_broker("second")
    start_app()
    eventually(connected)


def test_what_somebody_changed_or_removed_stays_so(network: None) -> None:
    start_broker("first")
    start_app()
    [ours] = eventually(connected)
    path = f"/integrations/{ours['id']}"
    change = {"config": {"port": 1884, "password": "first"}}
    ledfx("PATCH", path, change)
    start_broker("second")
    start_app()
    time.sleep(5)
    assert of_home_assistant()[0]["config"]["port"] == 1884

    ledfx("DELETE", path)
    start_app()
    time.sleep(5)
    assert of_home_assistant() == []


def test_off_and_on_again_makes_a_new_connection(network: None) -> None:
    start_broker("first")
    start_app()
    [first] = eventually(connected)
    start_app(lights_in_home_assistant=False)
    eventually(lambda: of_home_assistant() == [])
    eventually(lambda: not memory()["mqtt_done"])
    start_app()
    [second] = eventually(connected)
    assert second["id"] != first["id"]


def test_a_new_installation_with_the_old_settings_connects_nothing_again(
    network: None,
) -> None:
    """Home Assistant keeps LedFx's settings then, unless somebody says otherwise. Its
    integration, or a person, has deleted the connection through MQTT before."""
    start_broker("first")
    start_app()
    [ours] = eventually(connected)
    ledfx("DELETE", f"/integrations/{ours['id']}")
    docker("stop", "-t", "30", "app")
    docker("rm", "-v", "app")
    docker("volume", "rm", "app-data")
    start_app()
    time.sleep(5)
    assert of_home_assistant() == []


def test_an_update_keeps_what_an_older_app_remembered(network: None) -> None:
    """Up to 3.0.0rc2 it was in the folder that goes with the app. A field that this
    app doesn't know can come from a newer one."""
    start_broker("first")
    start_app()
    [ours] = eventually(connected)
    eventually(lambda: memory()["mqtt_done"])
    ledfx("DELETE", f"/integrations/{ours['id']}")
    old = json.dumps({**memory(), "from_a_newer_app": True})
    put_file("app", "/data/set-up.json", old)
    docker("exec", "app", "rm", MEMORY)
    start_app()
    eventually(lambda: "from_a_newer_app" not in memory())
    time.sleep(5)
    assert of_home_assistant() == []
    assert memory()["mqtt_done"]
    assert docker("exec", "app", "ls", "/data").split() == ["options.json"]


def test_it_goes_on_without_a_broker_and_takes_one_that_comes_later(
    network: None,
) -> None:
    start_app()
    assert of_home_assistant() == []
    start_broker("first")
    start_app()
    eventually(connected)


def test_it_chooses_no_sound_when_there_are_two_servers(network: None) -> None:
    start_python("music", "stand_in_music_assistant.py", MUSIC, "Kitchen")
    start_python("music2", "stand_in_music_assistant.py", MUSIC_2, "Studio")
    start_app()
    eventually(lambda: "Several Sendspin servers" in logs("app"), 30)
    assert ledfx("GET", "/sendspin-servers") == []


def test_the_next_start_goes_on_after_an_answer_it_could_not_read(
    network: None,
) -> None:
    start_app(ledfx_is="stand_in_ledfx.py")
    eventually(lambda: "asked: POST /sendspin-servers" in logs("app"), 30)
    assert (memory()["updates_done"], memory()["sound_done"]) == (True, False)

    # Now a LedFx that it can read, with the server that the first start added.
    server = {"server_url": f"ws://{MUSIC}:8927/sendspin", "client_name": "LedFx"}
    start_app(config={"sendspin_servers": {"music-assistant": server}})
    eventually(lambda: memory()["sound_done"])
    assert chosen_sound() == ["sendspin"]
    assert len(cast("list[object]", ledfx("GET", "/sendspin-servers"))) == 1


def test_a_server_that_somebody_added_is_not_chosen_for_them(network: None) -> None:
    server = {"server_url": f"ws://{MUSIC}:8927/sendspin", "client_name": "LedFx"}
    start_app(config={"sendspin_servers": {"mine": server}})
    eventually(lambda: memory()["sound_done"])
    assert sound()["chosen_id"] is None


def start_sound(source: str) -> None:
    """Home Assistant's sound server runs in another container."""
    server = (
        "HOME=/root exec pulseaudio -n --daemonize=no --exit-idle-time=-1 "
        f"--disable-shm=yes --load=module-{source}-source "
        "--load='module-native-protocol-unix auth-anonymous=1 "
        "socket=/run/audio/pulse.sock'"
    )
    docker(
        *("run", "-d", "--name", "sound", *IN_THE_NETWORK, "--user", "0"),
        *("-v", "sound-run:/run/audio", "--entrypoint", "sh", STAND_INS, "-c", server),
    )


def run_an_effect_that_hears_sound() -> None:
    strip = {"type": "dummy", "config": {"name": "Strip", "pixel_count": 30}}
    ledfx("POST", "/devices", strip)
    [light] = lights()
    ledfx("PUT", f"/virtuals/{light['id']}/effect", {"type": "energy", "config": {}})


def chosen_sound() -> list[str]:
    now = sound()
    return [i["kind"] for i in now["items"] if i["id"] == now["chosen_id"]]


def test_it_hears_the_sound_card_of_home_assistant(network: None) -> None:
    start_sound("sine")  # a tone
    start_app()
    inputs = sound()["items"]
    [default] = [i for i in inputs if i["kind"] == "system" and i["name"] == "default"]
    ledfx("PATCH", "/config", {"audio": {"audio_device_id": default["id"]}})
    run_an_effect_that_hears_sound()
    eventually(lambda: sound()["state"] == "running")


def test_music_assistant_can_come_after_an_effect_that_hears_sound(
    network: None,
) -> None:
    """By then LedFx has chosen the system's input by itself. Nobody else has."""
    start_sound("null")  # silence
    start_app()
    run_an_effect_that_hears_sound()
    eventually(lambda: chosen_sound() == ["system"])
    start_app()  # rc1 took that for somebody's choice here, and never looked again
    start_python("music", "stand_in_music_assistant.py", MUSIC, "Music Assistant")
    start_app()
    eventually(lambda: chosen_sound() == ["sendspin"])


@pytest.mark.parametrize(("source", "card"), [("sine", ""), ("null", "a card")])
def test_a_sound_card_that_somebody_uses_stays(
    network: None, source: str, card: str
) -> None:
    """LedFx hears something there, or somebody chose it on the app's page."""
    start_sound(source)
    start_app(card=card)
    run_an_effect_that_hears_sound()
    eventually(lambda: chosen_sound() == ["system"])
    start_python("music", "stand_in_music_assistant.py", MUSIC, "Music Assistant")
    start_app(card=card)
    eventually(lambda: memory()["sound_done"])
    assert chosen_sound() == ["system"]
    assert ledfx("GET", "/sendspin-servers") == []


def test_a_sound_card_that_plays_only_later_stays(network: None) -> None:
    """LedFx is still opening it, or the music pauses, while the app looks."""

    def mute(off_or_on: str) -> None:
        pactl = ("pactl", "-s", "unix:/run/audio/pulse.sock")
        docker("exec", "sound", *pactl, "set-source-mute", "sine_input", off_or_on)

    start_sound("sine")
    start_app()
    run_an_effect_that_hears_sound()
    eventually(lambda: chosen_sound() == ["system"])
    mute("1")
    start_python("music", "stand_in_music_assistant.py", MUSIC, "Music Assistant")
    start_app()
    eventually(lambda: sound()["state"] == "silent")
    time.sleep(6)  # the app has found Music Assistant
    mute("0")
    eventually(lambda: memory()["sound_done"], 30)
    assert chosen_sound() == ["system"]
    assert ledfx("GET", "/sendspin-servers") == []


def test_settings_from_another_ledfx_can_be_imported_on_the_page(network: None) -> None:
    start_app()
    config = json.loads((HERE / "old-config.json").read_text())
    ledfx("POST", "/config/import", config)
    eventually(lambda: [light["name"] for light in lights()] == ["Desk"])


def test_the_settings_of_an_older_app_work_when_copied(network: None) -> None:
    config = json.loads((HERE / "old-config.json").read_text())
    start_broker("first")
    start_app(config=config)
    names = {light["name"] for light in lights()}
    assert {virtual["config"]["name"] for virtual in config["virtuals"]} <= names
    eventually(lambda: memory()["mqtt_done"])
    # It has a connection to Home Assistant already: that one stays.
    assert [i["config"]["ip_address"] for i in of_home_assistant()] == ["192.0.2.8"]


def test_it_writes_nothing_that_apparmor_would_refuse(network: None) -> None:
    """Home Assistant's log would get a line for each try, and it looks every minute
    whether the app is healthy."""
    start_app()
    docker("exec", "app", "python", "/app/home_assistant.py", "--is-healthy")
    changed = [line.split(maxsplit=1)[1] for line in docker("diff", "app").splitlines()]
    assert [path for path in changed if path.startswith(("/usr/local/", "/app/"))] == []


OWN_RIGHTS = """
import os, pathlib, sys
for name in ("ledfx", "nginx"):
    pids = [p for p in pathlib.Path("/proc").glob("[0-9]*")
            if p.joinpath("comm").read_text().strip() == name]
    assert pids, name
    for status in (p.joinpath("status").read_text() for p in pids):
        rows = dict(row.split(":\t", 1) for row in status.splitlines() if ":\t" in row)
        assert "0" not in rows["Uid"].split(), (name, rows["Uid"])
        assert int(rows["CapEff"], 16) == 0, (name, rows["CapEff"])
"""
READS = "import pathlib, sys; pathlib.Path(sys.argv[1]).read_text()"


def test_ledfx_runs_without_the_rights_of_root(network: None) -> None:
    start_app(config={"virtuals": []})  # a file that root put there
    docker("exec", "app", "python", "-c", OWN_RIGHTS)
    strip = {"type": "dummy", "config": {"name": "Strip", "pixel_count": 30}}
    ledfx("POST", "/devices", strip)
    folder = docker("exec", "app", "stat", "-c", "%U", "/config", "/config/config.json")
    assert folder.split() == ["ledfx", "ledfx"]
    as_ledfx = ("exec", "--user", "ledfx", "app", "python", "-c", READS)
    docker(*as_ledfx, "/config/config.json")
    with pytest.raises(AssertionError, match="Permission"):
        docker(*as_ledfx, "/data/options.json")


def test_it_is_healthy_and_stops_in_time(network: None) -> None:
    start_app()
    docker("exec", "app", "python", "/app/home_assistant.py", "--is-healthy")
    before = time.monotonic()
    docker("stop", "-t", "30", "app")
    assert time.monotonic() - before < 25
    assert docker("inspect", "app", "-f", "{{.State.ExitCode}}").strip() == "0"
