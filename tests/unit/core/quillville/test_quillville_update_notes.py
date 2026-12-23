"""Update notes: the signed words for every version newer than the installed one.

``quill/core/quillville/update_notes.py``. The catalogue builder copies each
build's ``notes_summary`` out of the app's signed v2 feed -- only a feed that
verifies -- into the catalogue row's ``release_notes``; the window pairs those
words with the versions QuillVille can install, newest first, and says so when
a version has none. The open releases listing's text is never used.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

import pytest

from quill.core.quillville.catalog import (
    Catalogue,
    CatalogueError,
    merge_catalogues,
    parse_catalogue,
    parse_remote_catalogue,
    validate_app_field,
)
from quill.core.quillville.fetch import AppRelease
from quill.core.quillville.update_notes import (
    MAX_NOTES_PER_APP,
    NO_NOTES,
    ReleaseNote,
    UpdateNote,
    feed_release_notes,
    format_update_notes,
    notes_from_feed,
    parse_release_notes,
    release_notes_to_json,
    update_notes,
)
from quill.core.updater.feed import parse_feed

ROOT = Path(__file__).resolve().parents[4]
PUBLISHED = ROOT / "docs" / "site" / "updates" / "quillville-catalog-v1.json"


def _row(key: str = "demo", **extra: Any) -> dict[str, Any]:
    return {
        "key": key,
        "name": "Quill Demo",
        "summary": "A demo.",
        "asset_prefix": "Quill-Demo",
        "launcher_exe": "QuillDemo.exe",
        "portable_dir": "QuillDemo",
        "uninstall_display_name": "Quill Demo",
        **extra,
    }


def _release(version: str, day: str = "01", *, prerelease: bool = False) -> AppRelease:
    return AppRelease(
        app_key="demo",
        version=version,
        tag=f"quill-demo-v{version}",
        published_at=f"2026-12-{day}T10:00:00Z",
        notes=f"UNSIGNED listing text for {version}",
        prerelease=prerelease,
        kind="installer",
        asset_name=f"Quill-Demo-Setup-{version}.exe",
        url="https://github.com/Community-Access/quill/releases/download/x/y.exe",
        digest="a" * 64,
    )


def _feed_row(version: str, channels: list[str], notes: str, **extra: Any) -> dict[str, Any]:
    return {
        "version": version,
        "tag": f"quill-demo-v{version}",
        "channels": channels,
        "published_at": "2026-12-20T09:00:00Z",
        "notes_summary": notes,
        **extra,
    }


def _feed_bytes(*releases: dict[str, Any]) -> bytes:
    return json.dumps({
        "format": "quillville-release-feed/2",
        "app": "demo",
        "app_name": "Quill Demo",
        "sequence": 1,
        "generated_at": "2026-12-23T00:00:00Z",
        "expires_at": "2027-03-23T00:00:00Z",
        "releases": list(releases),
    }).encode("utf-8")


# -- the heading and the text ------------------------------------------------------------- #


def test_each_version_is_a_heading_line_then_its_notes() -> None:
    note = UpdateNote("3.2.0", "2026-12-23", "Two fixes.")
    assert note.heading == "Version 3.2.0, released 23 December 2026"
    assert note.text == "Version 3.2.0, released 23 December 2026\n\nTwo fixes."


def test_a_version_without_notes_says_so_and_without_a_date_leaves_it_out() -> None:
    assert UpdateNote("3.2.0", "", "").text == f"Version 3.2.0\n\n{NO_NOTES}"
    assert NO_NOTES == "No notes were published for this version."


def test_the_whole_box_is_newest_first_one_block_each() -> None:
    text = format_update_notes([UpdateNote("2.0", "", "B"), UpdateNote("1.1", "", "A")])
    assert text == "Version 2.0\n\nB\n\nVersion 1.1\n\nA"


# -- pairing the installable versions with the signed words -------------------------------- #


def test_only_versions_newer_than_the_installed_one_newest_first() -> None:
    releases = [_release("1.0.0", "01"), _release("1.2.0", "10"), _release("1.1.0", "05")]
    signed = [ReleaseNote("1.2.0", "2026-12-11T00:00:00Z", ("stable",), "Signed 1.2.")]
    notes = update_notes(releases, signed, "1.0.0", include_prereleases=False)
    assert [note.version for note in notes] == ["1.2.0", "1.1.0"]
    assert notes[0].notes == "Signed 1.2." and notes[0].date == "2026-12-11"
    assert notes[1].notes == "" and notes[1].date == "2026-12-05"  # the listing's date
    assert "UNSIGNED" not in format_update_notes(notes)
    assert NO_NOTES in format_update_notes(notes)


def test_a_stable_listener_never_sees_a_beta_and_a_beta_listener_does() -> None:
    releases = [_release("1.2.0-beta.1", "12", prerelease=True), _release("1.1.0", "05")]
    stable = update_notes(releases, [], "1.0.0", include_prereleases=False)
    beta = update_notes(releases, [], "1.0.0", include_prereleases=True)
    assert [n.version for n in stable] == ["1.1.0"]
    assert [n.version for n in beta] == ["1.2.0-beta.1", "1.1.0"]


def test_a_build_number_on_either_side_is_the_same_version() -> None:
    releases = [_release("3.1.1-build.1", "15")]
    signed = [ReleaseNote("3.1.1", "", ("stable",), "Signed.")]
    notes = update_notes(releases, signed, "3.1.0", include_prereleases=False)
    assert [(n.version, n.notes) for n in notes] == [("3.1.1", "Signed.")]


def test_nothing_newer_is_an_empty_list() -> None:
    assert update_notes([_release("1.0.0")], [], "1.0.0", include_prereleases=False) == []


# -- the catalogue field ------------------------------------------------------------------- #


def test_the_field_round_trips_and_ignores_keys_it_does_not_know() -> None:
    raw = [{"version": "1.2.0", "published_at": "x", "channels": ["stable"], "notes": "N", "z": 1}]
    parsed = parse_release_notes(raw)
    assert parsed == (ReleaseNote("1.2.0", "x", ("stable",), "N"),)
    assert release_notes_to_json(parsed) == [
        {"version": "1.2.0", "published_at": "x", "channels": ["stable"], "notes": "N"}
    ]


@pytest.mark.parametrize(
    "bad",
    [
        "notes",
        [{"version": "soon"}],
        [{"version": "1.0.0", "channels": ["nightly"]}],
        [{"version": "1.0.0", "notes": "x" * 4001}],
        [{"version": "1.0.0", "notes": 5}],
        [{"version": "1.0.0"}] * (MAX_NOTES_PER_APP + 1),
        ["not an object"],
    ],
)
def test_a_wrong_field_is_refused_as_the_catalogue_refuses(bad: object) -> None:
    with pytest.raises(CatalogueError):
        validate_app_field("release_notes", bad)


def test_a_remote_row_brings_its_notes_through_the_merge() -> None:
    builtin = parse_catalogue({"schema": 1, "apps": [_row()], "news": []})
    assert builtin.apps[0].release_notes == ()
    notes = [{"version": "1.2.0", "channels": ["stable"], "notes": "Signed."}]
    remote = parse_remote_catalogue({
        "schema": 1,
        "apps": [{"key": "demo", "release_notes": notes}],
    })
    merged = merge_catalogues(builtin, remote).catalogue
    assert isinstance(merged, Catalogue)
    assert merged.apps[0].release_notes == (ReleaseNote("1.2.0", "", ("stable",), "Signed."),)
    assert merged.apps[0].summary == "A demo."


def test_the_published_catalogue_reads_and_every_row_carries_the_field() -> None:
    published = json.loads(PUBLISHED.read_text(encoding="utf-8"))
    catalogue = parse_catalogue(published)
    assert all("release_notes" in row for row in published["apps"])
    weather = next(app for app in catalogue.apps if app.key == "weather")
    assert weather.release_notes, "Quill Weather's signed feed has notes"
    assert all(note.notes for note in weather.release_notes)


# -- the builder's half -------------------------------------------------------------------- #


def test_the_feed_gives_listed_unrevoked_builds_newest_first_one_per_version() -> None:
    feed = parse_feed(
        _feed_bytes(
            _feed_row("1.1.0+1", ["stable"], "Old."),
            _feed_row("1.2.0+2", ["stable", "beta"], "New, rebuilt."),
            _feed_row("1.2.0+1", ["beta"], "New, first build."),
            _feed_row("1.3.0+1", ["stable"], "Withdrawn.", revoked=True),
            _feed_row("1.0.0+1", [], "Unlisted."),
        ),
        app_key="demo",
    )
    rows = notes_from_feed(feed)
    assert [(r["version"], r["notes"]) for r in rows] == [
        ("1.2.0", "New, rebuilt."),
        ("1.1.0", "Old."),
    ]
    assert rows[0]["channels"] == ["beta", "stable"]


def _write_feed(root: Path, data: bytes, key: Any) -> None:
    folder = root / "docs" / "site" / "updates" / "v2"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "demo.json").write_bytes(data)
    signature = base64.b64encode(key.sign(data).signature).decode("ascii")
    (folder / "demo.json.sig").write_text(f"untrusted comment: test\nsig: {signature}\n")


def test_only_a_feed_that_verifies_gives_notes(tmp_path: Path) -> None:
    signing = pytest.importorskip("nacl.signing")
    key = signing.SigningKey.generate()
    keys = [bytes(key.verify_key)]
    data = _feed_bytes(_feed_row("1.2.0+1", ["stable"], "Signed."))
    _write_feed(tmp_path, data, key)
    found = feed_release_notes(["demo", "absent"], tmp_path, feed_keys=keys)
    assert found["demo"][0]["notes"] == "Signed."
    assert found["absent"] == []
    _write_feed(tmp_path, data, signing.SigningKey.generate())  # signed by someone else
    assert feed_release_notes(["demo"], tmp_path, feed_keys=keys) == {"demo": []}
