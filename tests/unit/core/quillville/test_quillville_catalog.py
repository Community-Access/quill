"""The catalogue model: what a hostile catalogue cannot do, and how the merge works."""

from __future__ import annotations

from typing import Any

import pytest
from quillville_fakes import app_row, catalogue_payload

from quill.core.quillville.catalog import (
    Catalogue,
    CatalogueError,
    app_by_key,
    catalogue_to_json,
    effective_min_quillville,
    merge_catalogues,
    needs_newer_quillville,
    parse_catalogue,
    parse_remote_catalogue,
    validate_app_field,
    visible_apps,
)


def test_a_good_catalogue_parses() -> None:
    catalogue = parse_catalogue(catalogue_payload(app_row("radio"), app_row("weather")))
    assert [app.key for app in catalogue.apps] == ["radio", "weather"]
    radio = catalogue.apps[0]
    assert radio.launcher_names == ("QuillRadio.exe",)
    assert radio.tasks == ("use radio",)


@pytest.mark.parametrize(
    "exe",
    [
        r"..\..\Windows\System32\cmd.exe",
        "C:\\Windows\\notepad.exe",
        "sub/QuillRadio.exe",
        "C:evil.exe",
        "QuillRadio.bat",
        "QuillRadio",
        ".exe",
        "",
        "Quill..Radio.exe",
        "QuillRadio.exe\x00.txt",
    ],
)
def test_launcher_must_be_a_bare_exe_name(exe: str) -> None:
    with pytest.raises(CatalogueError):
        parse_catalogue(catalogue_payload(app_row(launcher_exe=exe)))


def test_aliases_are_held_to_the_same_rule() -> None:
    with pytest.raises(CatalogueError):
        parse_catalogue(catalogue_payload(app_row(launcher_aliases=["ok.exe", "..\\bad.exe"])))


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("user_guide_url", "http://community-access.github.io/quill/"),
        ("user_guide_url", "file:///C:/Windows/"),
        ("user_guide_url", "javascript:alert(1)"),
        ("user_guide_url", "https://"),
        ("asset_prefix", "Quill_Radio"),
        ("asset_prefix", "Quill/Radio"),
        ("asset_prefix", "Quill Radio"),
        ("key", "Radio"),
        ("key", "quill-radio"),
        ("key", ""),
        ("portable_dir", "..\\Windows"),
        ("portable_dir", "C:\\Apps"),
        ("portable_dir", "a/b"),
        ("module", "os"),
        ("module", "quill.apps.radio; rm"),
        ("order", "10"),
        ("order", True),
        ("lit", "yes"),
        ("missing_signs", "not a list"),
        ("missing_signs", ["x" * 201]),
        ("min_quillville", "soon"),
        ("name", ""),
        ("name", "x" * 81),
        ("summary", "line\nbreak"),
        ("tasks", "not a list"),
        ("ipc_slot", "../lock"),
    ],
)
def test_hostile_fields_are_refused(field: str, value: Any) -> None:
    with pytest.raises(CatalogueError):
        parse_catalogue(catalogue_payload(app_row(**{field: value})))


def test_news_urls_must_be_https_too() -> None:
    payload = catalogue_payload(
        news=[{"id": "n1", "date": "2026-12-01", "title": "Hi", "url": "http://x.example"}]
    )
    with pytest.raises(CatalogueError):
        parse_catalogue(payload)


@pytest.mark.parametrize("schema", [0, 2, "1", None, True])
def test_an_unknown_schema_is_refused(schema: object) -> None:
    with pytest.raises(CatalogueError, match="schema"):
        parse_remote_catalogue(catalogue_payload(schema=schema))


@pytest.mark.parametrize("raw", [[], "catalogue", 3, None])
def test_a_non_object_is_refused(raw: object) -> None:
    with pytest.raises(CatalogueError):
        parse_remote_catalogue(raw)


def test_a_key_listed_twice_is_refused() -> None:
    with pytest.raises(CatalogueError, match="twice"):
        parse_remote_catalogue(catalogue_payload(app_row("radio"), app_row("radio")))


def test_unknown_fields_are_ignored_for_forward_compatibility() -> None:
    catalogue = parse_catalogue(catalogue_payload(app_row(sparkle=True)))
    assert catalogue.apps[0].key == "radio"


def test_a_complete_catalogue_needs_every_required_field() -> None:
    row = app_row()
    del row["launcher_exe"]
    with pytest.raises(CatalogueError, match="launcher_exe"):
        parse_catalogue(catalogue_payload(row))


def test_validate_app_field_refuses_unknown_names() -> None:
    with pytest.raises(CatalogueError):
        validate_app_field("run_this", "cmd.exe")


# -- merge -------------------------------------------------------------------------


def _builtin() -> Catalogue:
    return parse_catalogue(
        catalogue_payload(
            app_row("radio", order=20),
            app_row("weather", order=30),
            news=[{"id": "old", "date": "2026-11-01", "title": "Old news"}],
        )
    )


def test_no_remote_is_the_builtin_unchanged() -> None:
    builtin = _builtin()
    assert merge_catalogues(builtin, None).catalogue is builtin


def test_the_remote_wins_field_by_field() -> None:
    remote = parse_remote_catalogue(
        catalogue_payload({"key": "radio", "summary": "A better sentence."})
    )
    result = merge_catalogues(_builtin(), remote)
    radio = app_by_key(result.catalogue, "radio")
    assert radio is not None
    assert radio.summary == "A better sentence."
    assert radio.launcher_exe == "QuillRadio.exe"  # untouched: the remote did not say
    assert radio.asset_prefix == "Quill-Radio"
    assert result.remote_only == frozenset()


def test_an_app_only_the_remote_knows_appears_and_is_new() -> None:
    remote = parse_remote_catalogue(catalogue_payload(app_row("beacon", order=25)))
    result = merge_catalogues(_builtin(), remote)
    assert [app.key for app in result.catalogue.apps] == ["radio", "beacon", "weather"]
    assert result.remote_only == frozenset({"beacon"})


def test_an_incomplete_new_app_is_dropped_with_its_reason() -> None:
    remote = parse_remote_catalogue(catalogue_payload({"key": "ghost", "name": "Ghost"}))
    result = merge_catalogues(_builtin(), remote)
    assert app_by_key(result.catalogue, "ghost") is None
    assert result.dropped and result.dropped[0].startswith("ghost:")


def test_a_builtin_app_the_remote_leaves_out_is_kept() -> None:
    remote = parse_remote_catalogue(catalogue_payload(app_row("radio")))
    result = merge_catalogues(_builtin(), remote)
    assert app_by_key(result.catalogue, "weather") is not None


def test_remote_news_replaces_builtin_news_only_when_it_has_some() -> None:
    with_news = parse_remote_catalogue(
        catalogue_payload(news=[{"id": "new", "date": "2026-12-08", "title": "New"}])
    )
    assert [n.id for n in merge_catalogues(_builtin(), with_news).catalogue.news] == ["new"]
    payload = catalogue_payload()
    del payload["news"]
    without = parse_remote_catalogue(payload)
    assert [n.id for n in merge_catalogues(_builtin(), without).catalogue.news] == ["old"]


def test_a_hostile_remote_patch_cannot_reach_the_merge() -> None:
    with pytest.raises(CatalogueError):
        parse_remote_catalogue(catalogue_payload({"key": "radio", "launcher_exe": "..\\x.exe"}))


# -- gates -------------------------------------------------------------------------


def test_min_quillville_gates_an_app() -> None:
    catalogue = parse_catalogue(catalogue_payload(app_row(min_quillville="2.0.0")))
    app = catalogue.apps[0]
    assert needs_newer_quillville(app, "1.0.0", catalogue)
    assert not needs_newer_quillville(app, "2.0.0", catalogue)
    assert not needs_newer_quillville(app, "2.1.0", catalogue)


def test_the_catalogue_floor_applies_to_every_app() -> None:
    catalogue = parse_catalogue(catalogue_payload(app_row(), min_quillville="1.5.0"))
    app = catalogue.apps[0]
    assert effective_min_quillville(app, catalogue) == "1.5.0"
    assert needs_newer_quillville(app, "1.0.0", catalogue)


def test_unreleased_apps_show_only_in_a_dev_build() -> None:
    catalogue = parse_catalogue(catalogue_payload(app_row("radio"), app_row("beacon", lit=False)))
    assert [a.key for a in visible_apps(catalogue.apps, dev_build=False)] == ["radio"]
    assert [a.key for a in visible_apps(catalogue.apps, dev_build=True)] == ["radio", "beacon"]


def test_visible_apps_reads_the_family_release_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    catalogue = parse_catalogue(catalogue_payload(app_row("beacon", lit=False)))
    monkeypatch.setenv("QUILL_DEV_BUILD", "0")
    assert visible_apps(catalogue.apps) == []
    monkeypatch.setenv("QUILL_DEV_BUILD", "1")
    assert len(visible_apps(catalogue.apps)) == 1


def test_round_trip_through_json() -> None:
    catalogue = _builtin()
    assert parse_catalogue(catalogue_to_json(catalogue)) == catalogue
