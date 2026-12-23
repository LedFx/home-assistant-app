"""Which LedFx the release workflow brings to Home Assistant, and which it leaves."""

import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent.parent / ".github"))

from look import look, main  # noqa: E402


@pytest.mark.parametrize(
    ("newest", "made_for", "release"),
    [
        ("2.2.1", "3.0.0", "false"),  # older than the app can use
        ("2.10.0", "3.0.0", "false"),
        ("3.0.0", "3.0.0", "false"),  # the app has it
        ("3.0.1", "3.0.0", "true"),
        ("3.10.0", "3.9.0", "true"),
        ("3.9.1", "3.10.0", "false"),
    ],
)
def test_only_a_newer_ledfx_comes_in_by_itself(
    newest: str, made_for: str, release: str
) -> None:
    expected = {"app": newest, "ledfx": newest, "release": release}
    assert look(newest, made_for, "") == expected


@pytest.mark.parametrize("wanted", ["3.0.0", "3.0.0.1"])
def test_a_version_that_somebody_asks_for_is_published(wanted: str) -> None:
    expected = {"app": wanted, "ledfx": "3.0.0", "release": "true"}
    assert look("3.0.0", "3.0.0", wanted) == expected


def test_asking_for_a_version_without_its_ledfx_says_what_is_missing() -> None:
    with pytest.raises(SystemExit, match="needs LedFx 3.0.0, and the newest is 2.2.1"):
        look("2.2.1", "3.0.0", "3.0.0")


@pytest.mark.parametrize("arguments", [["v2.2.1"], ["v2.2.1", ""]])
def test_ledfx_2_is_left_alone_by_the_app_as_it_is(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    # "Run workflow" without a version gives an empty one.
    main(*arguments)
    assert "release=false" in capsys.readouterr().out.splitlines()
