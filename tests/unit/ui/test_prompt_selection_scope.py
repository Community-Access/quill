"""Run both library commands locally with no credentials, services or network."""

from types import SimpleNamespace
from unittest.mock import Mock

import pytest

wx = pytest.importorskip("wx")


def test_prompt_library_run_returns_only_the_input():
    from quill.ui.prompt_library_dialog import PromptLibraryDialog

    dialog = PromptLibraryDialog.__new__(PromptLibraryDialog)
    dialog._running = False
    dialog._hosted = True
    dialog.dialog = Mock()
    dialog._input = Mock()
    dialog._input.GetValue.return_value = "Write {document} here"
    dialog._document = "Chapter"
    dialog._doc_title = "Worksheet"
    dialog._current_prompt = lambda: SimpleNamespace(name="Read", text="Read {selection}")
    dialog._on_run(None)
    assert dialog.chosen == ("Read", "Read Write {document} here")
    dialog.dialog.EndModal.assert_called_once_with(wx.ID_OK)


def test_unified_library_run_uses_the_same_scope(monkeypatch):
    from quill.core.ai.library import LibraryItem
    from quill.ui import ai_library_dialog as ui

    dialog = ui.AILibraryDialog.__new__(ui.AILibraryDialog)
    dialog._running = False
    dialog._context = dict(selection="Heading {title}", document="Chapter", title="Worksheet")
    dialog._ensure_ai = lambda: True
    dialog._set_status = Mock()
    sink = SimpleNamespace(
        settings=SimpleNamespace(model="fixture", provider="fixture"),
        respond=Mock(return_value="done"),
    )
    dialog._backend = lambda: sink
    monkeypatch.setattr(ui, "wx", SimpleNamespace(CallAfter=Mock()))
    monkeypatch.setattr(
        ui,
        "threading",
        SimpleNamespace(Thread=lambda target, daemon: SimpleNamespace(start=target)),
    )
    dialog.run_item(LibraryItem("prompt", "example", "Read", "", "Read {selection}"))
    sink.respond.assert_called_once_with("Read Heading {title}")
