"""Writes a new version into the app: set_version.py APP_VERSION LEDFX_VERSION"""

import re
import sys
from pathlib import Path

APP = Path(__file__).parent.parent / "ledfx"
# The paragraph in both READMEs that says so while the app has a candidate of LedFx.
CANDIDATE_NOTE = r"^\*\*For now it has a candidate of LedFx.*?\n\n"


def replace_line(file: Path, pattern: str, line: str) -> None:
    text, count = re.subn(pattern, line, file.read_text(), flags=re.MULTILINE)
    if count != 1:
        raise SystemExit(f"{file.name} has {count} lines like {pattern}")
    file.write_text(text)


def take_out(file: Path, pattern: str) -> None:
    """Without a match nothing changes: an earlier finished version took it out."""
    text = file.read_text()
    file.write_text(re.sub(pattern, "", text, flags=re.MULTILINE | re.DOTALL))


def main(app_version: str, ledfx_version: str) -> None:
    for version in (app_version, ledfx_version):
        if not re.fullmatch(r"\d+\.\d+\.\d+(rc\d+)?(\.\d+)?", version):
            raise SystemExit(
                f"{version} is not a version like 3.0.0, 3.0.0.1 or 3.0.0rc1"
            )
    if app_version != ledfx_version and not app_version.startswith(f"{ledfx_version}."):
        raise SystemExit(f"{app_version} has to begin with LedFx's {ledfx_version}")
    replace_line(APP / "config.yaml", r"^version: .*$", f'version: "{app_version}"')
    new = f"ARG LEDFX_VERSION={ledfx_version}"
    replace_line(APP / "Dockerfile", r"^ARG LEDFX_VERSION=.*$", new)

    if "rc" not in app_version:
        take_out(APP / "config.yaml", r"^stage: experimental\n")
        for readme in (APP / "README.md", APP.parent / "README.md"):
            take_out(readme, CANDIDATE_NOTE)

    changes = APP / "CHANGELOG.md"
    if f"## {app_version}\n" not in changes.read_text():
        news = f"https://github.com/LedFx/LedFx/releases/tag/v{ledfx_version}"
        entry = f"## {app_version}\n\n- [LedFx {ledfx_version}]({news})\n\n"
        changes.write_text(entry + changes.read_text())


if __name__ == "__main__":
    main(*sys.argv[1:])
