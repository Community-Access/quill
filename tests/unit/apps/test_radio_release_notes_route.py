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


def test_stable_notes_name_the_published_version_in_all_bundled_formats():
    for extension in ["md", "html"]:
        text = (DOCS / f"release-notes-3.0.{extension}").read_text(encoding="utf-8")
        assert "3.0.4" in text
        assert "The 3.2 release" not in text
        assert "there was no public 3.2 release" in " ".join(text.split())
    with ZipFile(DOCS / "release-notes-3.0.epub") as book:
        pages = [
            ElementTree.fromstring(book.read(p)) for p in book.namelist() if p.endswith(".xhtml")
        ]
        text = " ".join(" ".join(root.itertext()) for root in pages)
        assert "3.0.4" in text
        assert "there was no public 3.2 release" in " ".join(text.split())
