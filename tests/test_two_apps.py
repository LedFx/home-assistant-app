"""LedFx, and LedFx (beta) for candidates: the same app twice, but for what is here."""

import re
from pathlib import Path

import pytest

ROOT = Path(__file__).parent.parent
SHARED = (
    "DOCS.md",
    "apparmor.txt",
    "icon.png",
    "logo.png",
    "translations/en.yaml",
)
OF_ITS_OWN = ("name", "version", "slug", "description", "panel_title", "stage")


def config(name: str) -> str:
    return (ROOT / name / "config.yaml").read_text()


@pytest.mark.parametrize("path", SHARED)
def test_what_both_apps_have_is_the_same(path: str) -> None:
    """After a change in ledfx: mise run beta."""
    of_both = [(ROOT / name / path).read_bytes() for name in ("ledfx", "ledfx_beta")]
    assert of_both[0] == of_both[1]


def test_home_assistant_treats_both_apps_the_same() -> None:
    own = re.compile(rf"#|({'|'.join(OF_ITS_OWN)}):")
    of_both = [
        [line for line in config(name).splitlines() if not own.match(line)]
        for name in ("ledfx", "ledfx_beta")
    ]
    assert of_both[0] == of_both[1]
