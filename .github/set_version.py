"""Writes a new version into the apps: set_version.py APP_VERSION LEDFX_VERSION

A finished version goes to LedFx and to LedFx (beta), a candidate to the beta only. If
the beta has a newer candidate already, it keeps that.
"""

import math
import re
import sys
from pathlib import Path

APPS = Path(__file__).parent.parent


def order(version: str) -> tuple[float, ...]:
    """Sorts versions: 3.0.0rc1, 3.0.0rc1.1, 3.0.0, 3.0.0.1, 3.0.1."""
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:rc(\d+))?(?:\.(\d+))?", version)
    if not match:
        raise SystemExit(f"{version} is not a version like 3.0.0, 3.0.0.1 or 3.0.0rc1")
    *of_ledfx, candidate, of_the_app = match.groups()
    return (
        *map(int, of_ledfx),
        int(candidate) if candidate else math.inf,
        int(of_the_app or 0),
    )


def version_of(app: str) -> str:
    config = (APPS / app / "config.yaml").read_text()
    [version] = re.findall(r'^version: "(.+)"$', config, flags=re.MULTILINE)
    return version


def replace_line(file: Path, pattern: str, line: str) -> None:
    text, count = re.subn(pattern, line, file.read_text(), flags=re.MULTILINE)
    if count != 1:
        raise SystemExit(f"{file.name} has {count} lines like {pattern}")
    file.write_text(text)


def main(app_version: str, ledfx_version: str) -> None:
    new = order(app_version)
    order(ledfx_version)
    if app_version != ledfx_version and not app_version.startswith(f"{ledfx_version}."):
        raise SystemExit(f"{app_version} has to begin with LedFx's {ledfx_version}")

    apps: list[str] = []
    if "rc" not in app_version:
        apps.append("ledfx")
    if new >= order(version_of("ledfx_beta")):
        apps.append("ledfx_beta")
        # What the tests of a change build with: the newest LedFx that people have.
        line = f"ARG LEDFX_VERSION={ledfx_version}"
        replace_line(APPS / "ledfx" / "Dockerfile", r"^ARG LEDFX_VERSION=.*$", line)

    news = f"https://github.com/LedFx/LedFx/releases/tag/v{ledfx_version}"
    entry = f"## {app_version}\n\n- [LedFx {ledfx_version}]({news})\n\n"
    for app in apps:
        config = APPS / app / "config.yaml"
        replace_line(config, r"^version: .*$", f'version: "{app_version}"')
        changes = APPS / app / "CHANGELOG.md"
        if f"## {app_version}\n" not in changes.read_text():
            changes.write_text(entry + changes.read_text())


if __name__ == "__main__":
    main(*sys.argv[1:])
