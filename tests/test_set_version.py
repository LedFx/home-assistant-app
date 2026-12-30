"""What the release workflow writes into the two apps for a new version."""

import itertools
import re
import shutil
from pathlib import Path

import pytest
import set_version

ROOT = Path(__file__).parent.parent
# Versions far ahead: the real ones, and the lists of changes, grow with every release.
CANDIDATE = "99.0.0rc1"
FINISHED = "99.0.0"


@pytest.fixture
def apps(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """A copy of both apps, as nothing here may change the real ones."""
    for name in ("ledfx", "ledfx_beta"):
        shutil.copytree(ROOT / name, tmp_path / name)
    monkeypatch.setattr(set_version, "APPS", tmp_path)
    return tmp_path


def version(apps: Path, name: str) -> str:
    text = (apps / name / "config.yaml").read_text()
    [found] = re.findall(r'^version: "(.+)"$', text, re.MULTILINE)
    return found


def ledfx_of_the_image(apps: Path) -> str:
    text = (apps / "ledfx" / "Dockerfile").read_text()
    [found] = re.findall(r"^ARG LEDFX_VERSION=(.+)$", text, re.MULTILINE)
    return found


def files(apps: Path) -> dict[str, bytes]:
    every = (path for path in apps.rglob("*") if path.is_file())
    return {str(path.relative_to(apps)): path.read_bytes() for path in every}


def changed(apps: Path, before: dict[str, bytes]) -> set[str]:
    return {name for name, content in files(apps).items() if content != before[name]}


@pytest.mark.parametrize(
    ("of_app", "of_ledfx"), [(FINISHED, FINISHED), (f"{FINISHED}.1", FINISHED)]
)
def test_a_finished_version_goes_to_both_apps(
    apps: Path, of_app: str, of_ledfx: str
) -> None:
    before = files(apps)
    set_version.main(of_app, of_ledfx)
    for name in ("ledfx", "ledfx_beta"):
        assert version(apps, name) == of_app
        changes = (apps / name / "CHANGELOG.md").read_text()
        assert changes.startswith(f"## {of_app}\n")
    assert ledfx_of_the_image(apps) == of_ledfx
    # And no other text.
    assert changed(apps, before) == {
        "ledfx/CHANGELOG.md",
        "ledfx/Dockerfile",
        "ledfx/config.yaml",
        "ledfx_beta/CHANGELOG.md",
        "ledfx_beta/config.yaml",
    }


@pytest.mark.parametrize("of_app", [CANDIDATE, f"{CANDIDATE}.1"])
def test_a_candidate_goes_to_the_beta_only(apps: Path, of_app: str) -> None:
    before = files(apps)
    set_version.main(of_app, CANDIDATE)
    assert version(apps, "ledfx_beta") == of_app
    assert ledfx_of_the_image(apps) == CANDIDATE
    assert changed(apps, before) == {
        "ledfx/Dockerfile",
        "ledfx_beta/CHANGELOG.md",
        "ledfx_beta/config.yaml",
    }


def test_the_finished_version_takes_the_place_of_its_candidate(apps: Path) -> None:
    set_version.main(CANDIDATE, CANDIDATE)
    set_version.main(FINISHED, FINISHED)
    assert version(apps, "ledfx_beta") == FINISHED
    changes = (apps / "ledfx_beta" / "CHANGELOG.md").read_text()
    headings = re.findall(r"^## (.+)$", changes, re.MULTILINE)
    assert headings[:2] == [FINISHED, CANDIDATE]
    assert CANDIDATE not in (apps / "ledfx" / "CHANGELOG.md").read_text()


def test_the_beta_keeps_a_candidate_that_is_newer(apps: Path) -> None:
    set_version.main("99.1.0rc1", "99.1.0rc1")
    set_version.main("99.0.1", "99.0.1")
    assert version(apps, "ledfx") == "99.0.1"
    assert version(apps, "ledfx_beta") == "99.1.0rc1"
    assert ledfx_of_the_image(apps) == "99.1.0rc1"


def test_an_entry_that_somebody_wrote_before_stays(apps: Path) -> None:
    changes = apps / "ledfx" / "CHANGELOG.md"
    changes.write_text(f"## {FINISHED}.1\n\n- Mended\n\n{changes.read_text()}")
    before = changes.read_bytes()
    set_version.main(f"{FINISHED}.1", FINISHED)
    assert changes.read_bytes() == before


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
    apps: Path, of_app: str, of_ledfx: str
) -> None:
    before = files(apps)
    with pytest.raises(SystemExit):
        set_version.main(of_app, of_ledfx)
    assert changed(apps, before) == set()


def test_versions_are_in_order() -> None:
    versions = ["3.0.0rc2", "3.0.0rc2.1", "3.0.0rc10", "3.0.0", "3.0.0.1", "3.0.1"]
    in_order = [set_version.order(version) for version in versions]
    assert all(one < next_one for one, next_one in itertools.pairwise(in_order))
