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
    for name in ("config.yaml", "Dockerfile", "CHANGELOG.md"):
        shutil.copy(ROOT / "ledfx" / name, tmp_path)
    monkeypatch.setattr(set_version, "APP", tmp_path)
    return tmp_path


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
    # Versions far ahead: the real list of changes grows with every release.
    set_version.main("99.0.0rc1", "99.0.0rc1")
    set_version.main("99.0.0", "99.0.0")
    headings = re.findall(
        r"^## (.+)$", (app / "CHANGELOG.md").read_text(), re.MULTILINE
    )
    assert headings[:2] == ["99.0.0", "99.0.0rc1"]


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
