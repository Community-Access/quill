"""Tests for the Pronunciation manager dialog logic (no audio, no real engine)."""

from __future__ import annotations

from pathlib import Path

import pytest  # type: ignore[import-not-found]

from tests.wx_session import shared_wx_app

wx = pytest.importorskip("wx")

from quill.core.speech.pronunciation import (  # noqa: E402
    PronunciationDictionary,
    PronunciationEntry,
)
from quill.ui.pronunciation_dictionary_dialog import (  # noqa: E402
    PronunciationDictionaryDialog,
    PronunciationEntryDialog,
    _slugify,
)


@pytest.fixture(scope="module")
def wx_app():
    app = shared_wx_app()
    yield app
    app.Destroy()


def test_slugify():
    assert _slugify("Client Names!") == "client_names"
    assert _slugify("  A B  ") == "a_b"


def test_entry_dialog_collects_fields(wx_app):
    frame = wx.Frame(None)
    try:
        dlg = PronunciationEntryDialog(frame, PronunciationEntry(term="GIF", replacement="jiff"))
        dlg._term.SetValue("SQL")
        dlg._spoken.SetValue("sequel")
        # simulate OK
        evt = wx.CommandEvent()
        dlg._on_ok(evt)
        assert dlg._result is not None
        assert dlg._result.term == "SQL"
        assert dlg._result.replacement == "sequel"
        dlg.dialog.Destroy()
    finally:
        frame.Destroy()


def test_manager_enabled_ids_track_toggle(wx_app, tmp_path: Path):
    frame = wx.Frame(None)
    try:
        dlg = PronunciationDictionaryDialog(frame, project_dir=None, enabled_ids=set())
        dlg._dicts = [
            PronunciationDictionary(id="a", name="A", enabled=True),
            PronunciationDictionary(id="b", name="B", enabled=False),
        ]
        dlg._refresh_dict_list()
        assert dlg.enabled_ids() == ["a"]
        # toggle B on via the checkbox path
        dlg._dict_list.SetSelection(1)
        dlg._on_select_dict()
        dlg._enabled.SetValue(True)
        dlg._on_toggle_enabled(None)
        assert set(dlg.enabled_ids()) == {"a", "b"}
        dlg.dialog.Destroy()
    finally:
        frame.Destroy()


def test_manager_add_and_remove_entry(wx_app):
    frame = wx.Frame(None)
    try:
        dlg = PronunciationDictionaryDialog(frame, project_dir=None, enabled_ids=set())
        dlg._dicts = [PronunciationDictionary(id="a", name="A")]
        dlg._refresh_dict_list()
        dlg._dict_list.SetSelection(0)
        dlg._on_select_dict()
        d = dlg._selected_dict()
        d.entries.append(PronunciationEntry(term="QUILL", replacement="kwill"))
        dlg._on_select_dict()
        assert dlg._entry_list.GetCount() == 1
        dlg._entry_list.SetSelection(0)
        dlg._on_remove_entry(None)
        assert dlg._entry_list.GetCount() == 0
        dlg.dialog.Destroy()
    finally:
        frame.Destroy()


def test_export_and_edit_have_separate_keys_and_edit_needs_a_word(wx_app):
    from quill.ui.menu_routes import mnemonic_of

    frame = wx.Frame(None)
    try:
        dlg = PronunciationDictionaryDialog(frame, project_dir=None, enabled_ids=set())
        dlg._dicts = [PronunciationDictionary(id="example", entries=[PronunciationEntry(term="A")])]
        dlg._refresh_dict_list()
        labels = [
            child.GetLabel()
            for child in dlg.dialog.GetChildren()
            if isinstance(child, (wx.Button, wx.StaticText, wx.CheckBox))
        ]
        keys = [key for label in labels if (key := mnemonic_of(label))]
        assert len(set(keys)) == len(keys)
        assert mnemonic_of(dlg._enabled.GetLabel()) == "X"
        assert mnemonic_of(dlg._edit.GetLabel()) == "E"
        assert not dlg._edit.IsEnabled()
        dlg._entry_list.SetSelection(0)
        event = wx.CommandEvent(wx.EVT_LISTBOX.typeId, dlg._entry_list.GetId())
        event.SetEventObject(dlg._entry_list)
        dlg._entry_list.GetEventHandler().ProcessEvent(event)
        assert dlg._edit.IsEnabled()
        dlg._on_remove_entry(None)
        assert not dlg._edit.IsEnabled()
        dlg.dialog.Destroy()
    finally:
        frame.Destroy()


def test_edit_selection_contract(monkeypatch):
    import sys
    from unittest.mock import MagicMock, Mock

    from quill.ui import pronunciation_dictionary_dialog as module
    from quill.ui.menu_routes import mnemonic_of

    controls = MagicMock()
    labels = []

    def widget(*args, label="", **kwargs):
        labels.append(label)
        return Mock(label=label)

    controls.Button.side_effect = controls.CheckBox.side_effect = (
        controls.StaticText.side_effect
    ) = widget
    dictionaries, entries = Mock(), Mock()
    controls.ListBox.side_effect = [dictionaries, entries]
    dictionaries.GetSelection.return_value = 0
    entries.GetSelection.return_value = -1
    monkeypatch.setitem(sys.modules, "wx", controls)
    for name in ("dip_size", "set_accessible_name", "apply_listbox_activation", "apply_modal_ids"):
        monkeypatch.setattr(module, name, Mock())
    dictionary = PronunciationDictionary(id="words", entries=[PronunciationEntry(term="A")])
    monkeypatch.setattr(module, "load_dictionaries", lambda _: [dictionary])
    dlg = PronunciationDictionaryDialog(None, project_dir=None, enabled_ids=set())
    keys = [k for label in labels if (k := mnemonic_of(label))]
    assert len(keys) == len(set(keys))
    assert mnemonic_of(dlg._enabled.label) == "X"
    assert mnemonic_of(dlg._edit.label) == "E"
    dlg._edit.Enable.assert_called_with(False)
    entries.GetSelection.return_value = 0
    entries.Bind.call_args.args[1](None)
    dlg._edit.Enable.assert_called_with(True)
    editor = Mock()
    editor.return_value.show.return_value = PronunciationEntry(term="B")
    monkeypatch.setattr(module, "PronunciationEntryDialog", editor)
    dlg._edit.Bind.call_args.args[1](None)
    assert dictionary.entries[0].term == "B"
    entries.SetFocus.assert_called_once()
    assert dictionary.enabled
