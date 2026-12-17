"""Hand-edited or damaged files must not crash a loader (finding #2669).

Window geometry's *load* was fixed in #4336; this covers the rest of the
finding: the snippet library, a screenshot project, a settings import, the
daily-note pattern, link de-duplication, inline tags in code, and the
geometry store's read-modify-write.
"""

from __future__ import annotations

import datetime as _dt
import json
from pathlib import Path

import pytest

from quill.core import snippets as snippets_mod
from quill.core.snippets import (
    SnippetLibrary,
    load_snippet_library,
    save_snippet_library,
    snippet_library_from_dict,
)

_GOOD_SNIPPET = {"id": "s1", "name": "Sig", "trigger": ";sig", "body": "Regards"}


@pytest.fixture
def library_path(tmp_path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "snippets" / "library.json"
    path.parent.mkdir()
    monkeypatch.setattr(snippets_mod, "snippet_library_path", lambda: path)
    return path


# --- snippets ---------------------------------------------------------------


@pytest.mark.parametrize("version", ["1e999", "Infinity", "NaN", '"two"', "[]", "true"])
def test_a_bad_snippet_library_version_keeps_the_snippets(library_path: Path, version) -> None:
    library_path.write_text(
        '{"version": ' + version + ', "snippets": [' + json.dumps(_GOOD_SNIPPET) + "]}",
        encoding="utf-8",
    )
    library = load_snippet_library()
    assert [s.id for s in library.snippets] == ["s1"]
    assert isinstance(library.version, int)


@pytest.mark.parametrize(
    "content",
    [b"{not json", b"\xff\xfe\x00garbage", b"[]", b'"just a string"', b"42"],
    ids=["bad-json", "bad-utf8", "list", "string", "number"],
)
def test_a_damaged_snippet_library_is_kept_aside_not_saved_over(
    library_path: Path, content: bytes
) -> None:
    library_path.write_bytes(content)
    library = load_snippet_library()
    assert library.snippets == []
    kept = library_path.with_name(library_path.name + ".bad-1")
    assert kept.read_bytes() == content, "the user's bytes are kept"
    save_snippet_library(library)  # the next save starts a fresh file, never over theirs
    assert kept.read_bytes() == content


def test_an_unreadable_snippet_library_is_never_saved_over(
    library_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    library_path.write_text(json.dumps({"version": 1, "snippets": [_GOOD_SNIPPET]}))
    real_read = Path.read_text

    def locked(self: Path, *args, **kwargs):
        if self == library_path:
            raise PermissionError(13, "sharing violation")
        return real_read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", locked)
    library = load_snippet_library()
    monkeypatch.setattr(Path, "read_text", real_read)
    assert library.snippets == []
    with pytest.raises(OSError):
        save_snippet_library(SnippetLibrary(version=1, snippets=[]))
    assert json.loads(library_path.read_text())["snippets"] == [_GOOD_SNIPPET]
    # Once it reads again, saving works again.
    assert [s.id for s in load_snippet_library().snippets] == ["s1"]
    save_snippet_library(load_snippet_library())


def test_an_import_file_that_is_damaged_is_not_moved(tmp_path, library_path: Path) -> None:
    source = tmp_path / "someone-elses.json"
    source.write_bytes(b"{nope")
    assert load_snippet_library(source).snippets == []
    assert source.read_bytes() == b"{nope"


def test_snippet_library_from_dict_survives_a_hostile_version() -> None:
    library = snippet_library_from_dict({"version": float("inf"), "snippets": [_GOOD_SNIPPET]})
    assert [s.id for s in library.snippets] == ["s1"]


# --- screenshot project -----------------------------------------------------


@pytest.mark.parametrize(
    "source",
    [[], "C:/x.png", None, {"path": "PLACEHOLDER"}, {"sha256": "0" * 64}],
    ids=["list", "string", "null", "no-sha256", "no-path"],
)
def test_a_damaged_screenshot_project_is_a_value_error(tmp_path, source) -> None:
    from quill.core.screenshot_project import ScreenshotProject

    image = tmp_path / "shot.png"
    image.write_bytes(b"not really a png")
    if isinstance(source, dict) and source.get("path") == "PLACEHOLDER":
        source = {"path": str(image)}
    project = tmp_path / "shot.quillshot.json"
    project.write_text(json.dumps({"schema_version": 1, "source": source}), encoding="utf-8")
    with pytest.raises(ValueError):
        ScreenshotProject.load(project)


@pytest.mark.parametrize(
    "body",
    [
        {"operations": [{"box": 5}]},
        {"operations": [{"box": None}]},
        {"source_extra": {"metadata": [1, 2]}},
    ],
    ids=["box-int", "box-null", "metadata-list"],
)
def test_a_damaged_screenshot_operation_is_a_value_error(tmp_path, body) -> None:
    from PIL import Image

    from quill.core.screenshot_project import ScreenshotProject
    from quill.core.studio_capture import verify_capture

    image = tmp_path / "shot.png"
    Image.new("RGB", (20, 20), "white").save(image)
    evidence = verify_capture(image, "Shot")
    source = {"path": str(image), "sha256": evidence.sha256, **body.get("source_extra", {})}
    raw = {"schema_version": 1, "source": source, "operations": body.get("operations", [])}
    project = tmp_path / "shot.quillshot.json"
    project.write_text(json.dumps(raw), encoding="utf-8")
    with pytest.raises(ValueError):
        ScreenshotProject.load(project)


# --- settings import ----------------------------------------------------------


@pytest.mark.parametrize("bad", [float("inf"), float("-inf")])
def test_one_bad_value_does_not_reject_a_whole_settings_import(bad) -> None:
    from quill.core.settings import Settings
    from quill.core.settings_registry import (
        import_portable_settings_with_report,
        import_settings,
    )

    raw = {"settings": {"indent_size": bad, "recent_files_limit": 7}}
    settings = import_settings(raw)
    assert settings.recent_files_limit == 7
    assert settings.indent_size == Settings().indent_size
    portable, _report = import_portable_settings_with_report(raw)
    assert portable.recent_files_limit == 7


# --- daily note pattern -------------------------------------------------------


@pytest.mark.parametrize(
    "pattern",
    ["Journal/{{date:%Q}}.md", "Journal/{{date:YYYY%}}.md", "J/{{date:100% YYYY}}.md"],
)
def test_a_percent_in_a_daily_note_pattern_does_not_break_open_today(pattern) -> None:
    from quill.core.vault.dailynotes import daily_note_relpath

    rel = daily_note_relpath(pattern, _dt.date(2026, 12, 12))
    assert rel.startswith(("Journal/", "J/"))
    assert "%" in rel  # written literally, as typed


def test_the_ordinary_daily_note_pattern_is_unchanged() -> None:
    from quill.core.vault.dailynotes import DEFAULT_PATTERN, daily_note_relpath

    assert daily_note_relpath(DEFAULT_PATTERN, _dt.date(2026, 12, 12)) == "Journal/2026-12-12.md"


# --- text links -----------------------------------------------------------------


def test_links_differing_only_in_path_case_are_both_kept() -> None:
    from quill.core.text_links import links_in_text

    found = links_in_text("See https://example.com/Docs/A and https://example.com/docs/a today")
    assert [link.url for link in found] == [
        "https://example.com/Docs/A",
        "https://example.com/docs/a",
    ]


def test_links_differing_only_in_host_case_are_one_link() -> None:
    from quill.core.text_links import links_in_text

    found = links_in_text("https://Example.COM/page and https://example.com/page/")
    assert len(found) == 1


# --- vault tags ---------------------------------------------------------------


def test_hashes_inside_code_are_not_tags() -> None:
    from quill.core.vault.note import parse_note

    text = (
        "Real #project tag.\n\n"
        "```c\n#include <stdio.h>\n```\n\n"
        "~~~css\na { color: #fff; }\n~~~\n\n"
        "Inline `#notatag` here and #another.\n"
    )
    assert parse_note(text, "n").tags == ("project", "another")


# --- window geometry store ------------------------------------------------------


def test_saving_geometry_never_writes_over_a_damaged_store(tmp_path) -> None:
    from quill.core.window_geometry import STORE_NAME, WindowGeometry, save_geometry

    store = tmp_path / STORE_NAME
    store.write_bytes(b'{"radio": {"width": 800, "height": 6')  # cut off mid-write
    save_geometry(tmp_path, "quill", WindowGeometry(maximized=False, width=900, height=700))
    kept = tmp_path / (STORE_NAME + ".bad-1")
    assert kept.read_bytes() == b'{"radio": {"width": 800, "height": 6'
    assert json.loads(store.read_text())["quill"]["width"] == 900


def test_saving_geometry_leaves_an_unreadable_store_alone(
    tmp_path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from quill.core.window_geometry import STORE_NAME, WindowGeometry, save_geometry

    store = tmp_path / STORE_NAME
    original = json.dumps({"radio": {"maximized": False, "width": 800, "height": 600}})
    store.write_text(original)
    real_read = Path.read_text

    def locked(self: Path, *args, **kwargs):
        if self == store:
            raise PermissionError(13, "sharing violation")
        return real_read(self, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", locked)
    save_geometry(tmp_path, "quill", WindowGeometry(maximized=True))
    monkeypatch.setattr(Path, "read_text", real_read)
    assert store.read_text() == original, "Radio's size was not replaced by {quill}"
