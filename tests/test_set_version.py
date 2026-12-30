"""What the release workflow writes into the app for a new version."""

import re
import shutil
from pathlib import Path

import pytest
import set_version

ROOT = Path(__file__).parent.parent


@pytest.fixture
def app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A copy of the app, as nothing here may change the real one."""
    copy = tmp_path / "ledfx"
    copy.mkdir()
    for name in ("config.yaml", "Dockerfile", "CHANGELOG.md", "README.md"):
        shutil.copy(ROOT / "ledfx" / name, copy)
    shutil.copy(ROOT / "README.md", tmp_path)
    monkeypatch.setattr(set_version, "APP", copy)
    return copy


def versions(app: Path) -> tuple[str, str]:
    [of_app] = re.findall(
        r'^version: "(.+)"$', (app / "config.yaml").read_text(), re.MULTILINE
    )
    dockerfile = (app / "Dockerfile").read_text()
    [of_ledfx] = re.findall(r"^ARG LEDFX_VERSION=(.+)$", dockerfile, re.MULTILINE)
    return of_app, of_ledfx


@pytest.mark.parametrize(
    ("of_app", "of_ledfx"),
    [
        ("3.0.0rc1", "3.0.0rc1"),
        ("3.0.0rc1.1", "3.0.0rc1"),
        ("3.0.0", "3.0.0"),
        ("3.0.0.1", "3.0.0"),
    ],
)
def test_a_version_goes_into_the_app(app: Path, of_app: str, of_ledfx: str) -> None:
    set_version.main(of_app, of_ledfx)
    assert versions(app) == (of_app, of_ledfx)
    assert (app / "CHANGELOG.md").read_text().count(f"## {of_app}\n") == 1


def test_the_finished_version_comes_above_its_candidate(app: Path) -> None:
    set_version.main("3.0.0rc1", "3.0.0rc1")
    set_version.main("3.0.0", "3.0.0")
    headings = re.findall(
        r"^## (.+)$", (app / "CHANGELOG.md").read_text(), re.MULTILINE
    )
    assert headings[:2] == ["3.0.0", "3.0.0rc1"]


def what_people_read(app: Path) -> list[str]:
    return [file.read_text() for file in (app / "README.md", app.parent / "README.md")]


@pytest.mark.parametrize("of_app", ["3.0.0", "3.0.0.1"])
def test_a_finished_version_is_no_candidate_any_more(app: Path, of_app: str) -> None:
    set_version.main(of_app, "3.0.0")
    assert "stage:" not in (app / "config.yaml").read_text()
    for text in what_people_read(app):
        assert "candidate" not in text
        assert "\n\n\n" not in text
        assert text.startswith("# LedFx")
        assert text.endswith("\n")


def test_the_next_finished_version_finds_nothing_to_take_out(app: Path) -> None:
    set_version.main("3.0.0", "3.0.0")
    before = what_people_read(app)
    set_version.main("3.0.1", "3.0.1")
    assert versions(app) == ("3.0.1", "3.0.1")
    assert what_people_read(app) == before


def test_a_candidate_changes_nothing_that_people_read(app: Path) -> None:
    before = what_people_read(app)
    stage = "stage: experimental" in (app / "config.yaml").read_text()
    set_version.main("3.0.0rc2", "3.0.0rc2")
    assert what_people_read(app) == before
    assert ("stage: experimental" in (app / "config.yaml").read_text()) == stage


@pytest.mark.parametrize(
    ("of_app", "of_ledfx"),
    [
        ("3.0.0", "3.0.0rc1"),
        ("3.0.0rc1", "3.0.0"),
        ("3.0.0rc10", "3.0.0rc1"),
        ("3.0.0-rc.1", "3.0.0-rc.1"),  # not how LedFx names its candidates
        ("edge", "edge"),
    ],
)
def test_a_version_that_does_not_fit_changes_nothing(
    app: Path, of_app: str, of_ledfx: str
) -> None:
    before = versions(app)
    with pytest.raises(SystemExit):
        set_version.main(of_app, of_ledfx)
    assert versions(app) == before
