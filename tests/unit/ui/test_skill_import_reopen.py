"""Exercise the import command with a disposable store and no skill execution."""

from unittest.mock import Mock

import pytest

from quill.core.skill_pack import SQP_SCHEMA
from quill.core.skill_store import SkillStore
from quill.ui import skill_library_dialog as ui

SOURCE = f"""---
schema: {SQP_SCHEMA}
name: Library example
description: A test skill.
author: Tester
version: 2.1.0
---

# Step 1: Example

Summarize {{selection}}.
"""


def library(root):
    d = object.__new__(ui.SkillLibraryDialog)
    d._store = SkillStore(root / "skills")
    d._skill_files = []
    d._packs = {}
    d._list = Mock()
    d._list.GetCount.side_effect = lambda: len(d._packs)
    d._list.FindString.return_value = ui.wx.NOT_FOUND
    d._on_select = Mock()
    d.dialog = Mock()
    d._status = Mock()
    d._announce = Mock()
    d._populate()
    return d


def choose(monkeypatch, path):
    picker = Mock()
    picker.GetPath.return_value = str(path)
    picker.ShowModal.return_value = ui.wx.ID_OK
    monkeypatch.setattr(ui.wx, "FileDialog", Mock(return_value=picker))
    monkeypatch.setattr(ui, "show_modal_dialog", lambda *_a, **_kw: ui.wx.ID_OK, raising=False)
    monkeypatch.setattr(ui, "show_message_box", Mock())
    return picker


def test_import_survives_source_move_and_respects_disable(tmp_path, monkeypatch):
    path = tmp_path / "input.sqp"
    path.write_text(SOURCE, encoding="utf-8")
    picker = choose(monkeypatch, path)
    first = library(tmp_path)
    first._on_import(None)
    path.rename(tmp_path / "moved.sqp")
    second = library(tmp_path)
    assert list(second._packs) == ["Library example"]
    picker.Destroy.assert_called_once()
    second._store.disable("library-example")
    assert not library(tmp_path)._packs


@pytest.mark.parametrize("case", ["storage", "invalid", "conflict"])
def test_failed_import_reports_and_preserves_listing(tmp_path, monkeypatch, case):
    path = tmp_path / "input.sqp"
    path.write_text("invalid" if case == "invalid" else SOURCE, encoding="utf-8")
    choose(monkeypatch, path)
    d = library(tmp_path)
    if case == "storage":
        monkeypatch.setattr(d._store, "add_source", Mock(side_effect=OSError()))
    if case == "conflict":
        d._store.add_source(SOURCE.replace("Summarize", "Describe"))
        d._populate()
    before = d._packs.copy()
    d._on_import(None)
    assert d._packs == before
    assert "could not" in d._announce.call_args.args[0].lower()
    if case == "conflict":
        assert "Describe" in d._store.all()[0].source
