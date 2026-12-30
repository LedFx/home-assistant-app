"""Which LedFx the release workflow brings to Home Assistant, and which it leaves."""

import re
from pathlib import Path

import pytest
import set_version
from look import look, main


@pytest.mark.parametrize(
    ("newest", "made_for", "release"),
    [
        ("2.2.1", "3.0.0", "false"),  # older than the app can use
        ("2.10.0", "3.0.0", "false"),
        ("3.0.0", "3.0.0", "false"),  # the app has it
        ("3.0.1", "3.0.0", "true"),
        ("3.10.0", "3.9.0", "true"),
        ("3.9.1", "3.10.0", "false"),
        ("2.2.1", "3.0.0rc1", "false"),
        ("3.0.0", "3.0.0rc1", "true"),  # the finished version after its candidate
        ("3.0.1", "3.0.0rc2", "true"),
        ("3.0.0rc2", "3.0.0rc1", "false"),  # somebody has to ask for a candidate
        ("3.1.0rc1", "3.0.0", "false"),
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


@pytest.mark.parametrize(
    ("wanted", "made_for", "ledfx"),
    [
        ("3.0.0rc1", "3.0.0rc1", "3.0.0rc1"),  # the first version of the app
        ("3.0.0rc1.1", "3.0.0rc1", "3.0.0rc1"),  # a change to the app alone
        ("3.0.0rc2", "3.0.0rc1", "3.0.0rc2"),
        ("3.0.0rc10", "3.0.0rc9", "3.0.0rc10"),
        ("3.1.0rc1", "3.0.0", "3.1.0rc1"),
    ],
)
def test_a_candidate_is_published_when_somebody_asks_for_it(
    wanted: str, made_for: str, ledfx: str
) -> None:
    # LedFx's newest finished release is an older one then.
    expected = {"app": wanted, "ledfx": ledfx, "release": "true"}
    assert look("2.2.1", made_for, wanted) == expected


@pytest.mark.parametrize(
    ("newest", "made_for", "wanted"),
    [
        ("2.2.1", "3.0.0", "3.0.0"),
        ("2.2.1", "3.0.0rc1", "3.0.0"),  # not out yet
        ("3.0.0", "3.0.0", "3.0.0rc1"),
        ("2.2.1", "3.0.0rc2", "3.0.0rc1"),
    ],
)
def test_a_version_with_an_older_ledfx_is_refused(
    newest: str, made_for: str, wanted: str
) -> None:
    with pytest.raises(SystemExit):
        look(newest, made_for, wanted)


@pytest.mark.parametrize("arguments", [["v2.2.1"], ["v2.2.1", ""]])
def test_ledfx_2_is_left_alone_by_the_app_as_it_is(
    arguments: list[str], capsys: pytest.CaptureFixture[str]
) -> None:
    # "Run workflow" without a version gives an empty one.
    main(*arguments)
    assert "release=false" in capsys.readouterr().out.splitlines()


@pytest.mark.parametrize(
    ("wanted", "says"),
    [
        ("", "app=3.0.1 ledfx=3.0.1 release=true"),
        ("3.1.0rc3", "app=3.1.0rc3 ledfx=3.1.0rc3 release=true"),
        ("3.1.0rc1", "3.1.0rc1 would have LedFx 3.1.0rc1, and the app needs 3.1.0rc2"),
    ],
)
def test_a_candidate_is_compared_with_the_beta_and_a_finished_version_with_the_other(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
    wanted: str,
    says: str,
) -> None:
    for name, version in (("ledfx", "3.0.0.1"), ("ledfx_beta", "3.1.0rc2")):
        (tmp_path / name).mkdir()
        (tmp_path / name / "config.yaml").write_text(f'version: "{version}"\n')
    monkeypatch.setattr(set_version, "APPS", tmp_path)
    try:
        main("v3.0.1", wanted)
        said = " ".join(capsys.readouterr().out.split())
    except SystemExit as error:
        said = str(error)
    assert said == says
