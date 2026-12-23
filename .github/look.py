"""Says whether a version of the app is to be published, as lines for GITHUB_OUTPUT:

    look.py LEDFX_TAG [APP_VERSION]

LEDFX_TAG is LedFx's newest release. Without APP_VERSION only a LedFx newer than the
one the app is made for counts. With an older one, or the same, there is nothing to do,
and that is no error.
"""

import re
import sys
from pathlib import Path

DOCKERFILE = Path(__file__).parent.parent / "ledfx" / "Dockerfile"


def numbers(version: str) -> tuple[int, ...]:
    if not re.fullmatch(r"\d+\.\d+\.\d+", version):
        raise SystemExit(f"{version} is not a version of LedFx like 3.0.0")
    return tuple(int(part) for part in version.split("."))


def look(newest: str, made_for: str, wanted: str) -> dict[str, str]:
    if wanted and numbers(newest) < numbers(made_for):
        raise SystemExit(f"The app needs LedFx {made_for}, and the newest is {newest}")
    release = bool(wanted) or numbers(newest) > numbers(made_for)
    return {
        "app": wanted or newest,
        "ledfx": newest,
        "release": "true" if release else "false",
    }


def main(tag: str, wanted: str = "") -> None:
    [made_for] = re.findall(
        r"^ARG LEDFX_VERSION=(.+)$", DOCKERFILE.read_text(), flags=re.MULTILINE
    )
    for name, value in look(tag.removeprefix("v"), made_for, wanted).items():
        print(f"{name}={value}")


if __name__ == "__main__":
    main(*sys.argv[1:])
