"""Exercise Radio's real Help bindings and packaged-document lookup offline."""

from __future__ import annotations

import functools
import itertools
import shutil
import sys
import webbrowser
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock
from xml.etree import ElementTree
from zipfile import ZipFile

import pytest

from quill.apps import radio_help_docs
from quill.ui import whats_new

DOCS = Path(__file__).resolve().parents[3] / "standalone" / "radio" / "docs"


@pytest.mark.parametrize("edition", ["installed", "portable"])
@pytest.mark.parametrize(
    ("version", "stem"),
    [("3.0.4", "release-notes-3.0"), ("4.0.0-beta.1", "release-notes-4.0")],
)
def test_help_opens_the_running_radios_documents(tmp_path, monkeypatch, edition, version, stem):
    pytest.importorskip("wx")
    from quill.ui.app_shell import AppShellFrame

    app = tmp_path / "Quill Radio"
    folder = app / "docs"
    folder.mkdir(parents=True)
    for document in ("userguide", "release-notes-3.0", "release-notes-4.0", "CHANGELOG", "prd"):
        shutil.copyfile(DOCS / f"{document}.html", folder / f"{document}.html")
    (app / "quill-app-version.ini").write_text(
        f"[app]\nversion={version}\nversion_build={version}+7\n", encoding="utf-8"
    )
    if edition == "installed":
        runtime = tmp_path / "shared-runtime"
        runtime.mkdir()
        (runtime / "quill-app-version.ini").write_text("[app]\nversion=9.9.9\n", encoding="utf-8")
        monkeypatch.setenv("QUILL_LAUNCHER_DIR", str(app))
        monkeypatch.setattr(sys, "executable", str(runtime / "QuillVilleRuntime.exe"))
    else:
        monkeypatch.delenv("QUILL_LAUNCHER_DIR", raising=False)
        monkeypatch.setattr(sys, "executable", str(app / "pythonw.exe"))

    host = SimpleNamespace(
        _announce=Mock(), frame=Mock(), _menu_label=lambda label, _command: label
    )
    host.open_app_document = AppShellFrame.open_app_document.__get__(host)
    host._doc_candidates = AppShellFrame._doc_candidates.__get__(host)
    menu = Mock()
    wx = SimpleNamespace(NewIdRef=itertools.count().__next__, EVT_MENU=object())
    radio_help_docs.install_help_items(host, menu, wx)
    ids = {call.args[1].split("\t")[-1]: call.args[0] for call in menu.Append.call_args_list}
    handlers = {call.kwargs["id"]: call.args[1] for call in host.frame.Bind.call_args_list}
    browser = Mock(return_value=True)
    monkeypatch.setattr(webbrowser, "open", browser)
    for key, expected in (("Shift+F1", stem), ("Ctrl+F1", "userguide"), ("Alt+Shift+F1", "prd")):
        handlers[ids[key]](None)
        browser.assert_called_once_with((folder / f"{expected}.html").as_uri())
        browser.reset_mock()
    monkeypatch.setattr(
        whats_new, "open_whats_new", functools.partial(whats_new.open_whats_new, open_url=browser)
    )
    handlers[ids["Ctrl+Shift+F1"]](None)
    browser.assert_called_once_with((folder / "CHANGELOG.html").as_uri())


def test_stable_and_preview_instructions_do_not_prescribe_an_unreleased_download():
    stable = (DOCS / "release-notes-3.0.md").read_text(encoding="utf-8")
    assert "Version 3.0.4, released 2026-09-28" in stable
    assert "The 3.2 release" not in stable
    for stem in ("release-notes-4.0", "userguide", "CHANGELOG", "announcement-3.0", "prd"):
        text = (DOCS / f"{stem}.md").read_text(encoding="utf-8")
        assert "3.0.4" in text
        assert "Quill-Radio-Setup-Shared-4.0.0.exe" not in text
        assert "Quill-Radio-Portable-4.0.0.zip" not in text
        assert "Quill-Radio-Setup-Shared-3.2.0.exe" not in text
    preview = (DOCS / "release-notes-4.0.md").read_text(encoding="utf-8")
    assert "preview" in preview.splitlines()[0].lower()
    assert "3.0.4 on Stable" in preview
    assert "Every update after this one installs itself" not in preview


@pytest.mark.parametrize(
    "source",
    [DOCS.parent / "CHANGELOG.md"]
    + [
        DOCS / f"{stem}.md"
        for stem in (
            "userguide",
            "release-notes-3.0",
            "release-notes-4.0",
            "CHANGELOG",
            "prd",
            "tutorials",
            "announcement-3.0",
        )
    ],
)
def test_radio_help_renders_are_accessible_and_have_well_formed_book_pages(source):
    html = source.with_suffix(".html").read_text(encoding="utf-8")
    assert "<html" in html and 'lang="en"' in html and "<main" in html
    with ZipFile(source.with_suffix(".epub")) as book:
        assert book.read("mimetype") == b"application/epub+zip"
        pages = [name for name in book.namelist() if name.endswith(".xhtml")]
        assert pages
        for name in pages:
            ElementTree.fromstring(book.read(name))


def test_station_report_instructions_distinguish_old_drafts_from_preview():
    guide = " ".join((DOCS / "userguide.md").read_text(encoding="utf-8").split())
    tutorial = (DOCS / "tutorials.md").read_text(encoding="utf-8")
    requirements = (DOCS / "prd.md").read_text(encoding="utf-8")
    for document in (guide, tutorial):
        assert "withheld for privacy" in document and "none resolved" in document
        assert "private feed" in document
        assert "stream, source and country" not in document
    assert "safe to place on the clipboard" not in requirements
    for changelog in (DOCS / "CHANGELOG.md", DOCS.parent / "CHANGELOG.md"):
        text = " ".join(changelog.read_text(encoding="utf-8").split())
        assert "#3555" in text
        assert "never your name, email, or file paths" not in text
