"""Says whether a version of the app is to be published, as lines for GITHUB_OUTPUT:

    look.py LEDFX_TAG [APP_VERSION]

LEDFX_TAG is LedFx's newest finished release. Without APP_VERSION only a LedFx newer than
the one the app is made for counts. With an older one, or the same, there is nothing to
do, and that is no error. A candidate such as 3.0.0rc1 is published only when APP_VERSION
names it, and comes before 3.0.0.
"""

import math
import re
import sys
from pathlib import Path

DOCKERFILE = Path(__file__).parent.parent / "ledfx" / "Dockerfile"


def order(version: str) -> tuple[float, ...]:
    match = re.fullmatch(r"(\d+)\.(\d+)\.(\d+)(?:rc(\d+))?", version)
    if not match:
        raise SystemExit(f"{version} is not a version of LedFx like 3.0.0 or 3.0.0rc1")
    return tuple(math.inf if part is None else int(part) for part in match.groups())


def look(newest: str, made_for: str, wanted: str) -> dict[str, str]:
    candidate = re.match(r"\d+\.\d+\.\d+rc\d+", wanted)
    ledfx = candidate[0] if candidate else newest
    if wanted and order(ledfx) < order(made_for):
        raise SystemExit(
            f"{wanted} would have LedFx {ledfx}, and the app needs {made_for}"
        )
    release = bool(wanted) or ("rc" not in ledfx and order(ledfx) > order(made_for))
    return {
        "app": wanted or newest,
        "ledfx": ledfx,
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
