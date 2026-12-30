"""Says whether a version of the app is to be published, as lines for GITHUB_OUTPUT:

    look.py LEDFX_TAG [APP_VERSION]

LEDFX_TAG is LedFx's newest finished release. Without APP_VERSION only a LedFx newer than
the one in the app counts. With an older one, or the same, there is nothing to do, and
that is no error. A candidate such as 3.0.0rc1 is published only when APP_VERSION names
it. It goes to LedFx (beta), so it is compared with that one, and comes before 3.0.0.
"""

import re
import sys

from set_version import order, version_of


def ledfx_in(app_version: str) -> str:
    """3.0.0.1 has LedFx 3.0.0, and 3.0.0rc1.1 has LedFx 3.0.0rc1."""
    match = re.match(r"\d+\.\d+\.\d+(rc\d+)?", app_version)
    return match[0] if match else app_version


def look(newest: str, made_for: str, wanted: str) -> dict[str, str]:
    ledfx = ledfx_in(wanted) if "rc" in wanted else newest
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
    made_for = ledfx_in(version_of("ledfx_beta" if "rc" in wanted else "ledfx"))
    for name, value in look(tag.removeprefix("v"), made_for, wanted).items():
        print(f"{name}={value}")


if __name__ == "__main__":
    main(*sys.argv[1:])
